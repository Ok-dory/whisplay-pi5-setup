#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MAX17040 -> PiSugar-protocol shim (voltage-based SOC).
Serves TCP 0.0.0.0:8423 : "get battery", "get battery_v", "get model"
"""
import socket, threading, time
from smbus2 import SMBus

I2C_BUS  = 1
ADDR     = 0x36
REG_VCELL = 0x02

# 18650 1S discharge curve under light load (V, %)
CURVE = [
    (4.20, 100), (4.15, 97), (4.10, 94), (4.05, 90), (4.00, 86),
    (3.95, 81),  (3.90, 75), (3.85, 69), (3.80, 62), (3.75, 55),
    (3.70, 48),  (3.65, 41), (3.60, 34), (3.55, 27), (3.50, 21),
    (3.45, 15),  (3.40, 10), (3.35, 6),  (3.30, 3),  (3.20, 1), (3.00, 0),
]

def volt_to_soc(v):
    if v >= CURVE[0][0]:
        return 100.0
    if v <= CURVE[-1][0]:
        return 0.0
    for i in range(len(CURVE) - 1):
        v1, s1 = CURVE[i]
        v2, s2 = CURVE[i + 1]
        if v2 <= v <= v1:
            return s2 + (v - v2) * (s1 - s2) / (v1 - v2)
    return 0.0


class Gauge(object):
    CHG_OFFSET = 0.12     # terminal voltage sits this much above the cell while charging
    EMA_ALPHA  = 0.016    # slow reference, tau ~ 2 min at a 2 s sample period

    def __init__(self):
        self.bus = SMBus(I2C_BUS)
        self.samples = []
        self.volt = 0.0
        self.soc = None
        self.ok = False
        self.slow = None
        self.charging = False
        t = threading.Thread(target=self._loop)
        t.daemon = True
        t.start()

    def _read_volt(self):
        raw = self.bus.read_word_data(ADDR, REG_VCELL)
        raw = ((raw & 0xFF) << 8) | (raw >> 8)   # byte swap
        return (raw >> 4) * 0.00125

    def _loop(self):
        while True:
            try:
                v = self._read_volt()
                if 2.5 < v < 4.5:
                    self.samples.append(v)
                    if len(self.samples) > 9:
                        self.samples.pop(0)
                    med = sorted(self.samples)[len(self.samples) // 2]
                    self.volt = med

                    # charge detection: compare against a slow-moving reference.
                    # rising faster than the reference => current is flowing in.
                    if self.slow is None:
                        self.slow = med
                    else:
                        self.slow += (med - self.slow) * self.EMA_ALPHA
                    drift = med - self.slow
                    if drift > 0.004 or med >= 4.15:
                        self.charging = True
                    elif drift < -0.002:
                        self.charging = False

                    if self.charging:
                        s = 100.0 if med > 4.13 else volt_to_soc(med - self.CHG_OFFSET)
                    else:
                        s = volt_to_soc(med)
                    # first reading snaps, afterwards smooth
                    self.soc = s if self.soc is None else (self.soc * 0.85 + s * 0.15)
                    self.ok = True
            except Exception as e:
                print("[battery] read error:", repr(e), flush=True)
            time.sleep(2)

    def percent(self):
        if self.soc is None:
            return 50
        return int(round(max(0.0, min(100.0, self.soc))))


GAUGE = Gauge()


def handle(conn):
    try:
        conn.settimeout(10)
        buf = b""
        while True:
            data = conn.recv(256)
            if not data:
                break
            buf += data
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                cmd = line.decode("utf-8", "ignore").strip()
                if not cmd:
                    continue
                if cmd == "get battery":
                    reply = "battery: %d\n" % GAUGE.percent()
                elif cmd == "get battery_v":
                    reply = "battery_v: %.3f\n" % GAUGE.volt
                elif cmd == "get battery_charging":
                    reply = "battery_charging: %s\n" % ("true" if GAUGE.charging else "false")
                elif cmd == "get model":
                    reply = "model: PiSugar 3\n"
                else:
                    reply = "Invalid command\n"
                conn.sendall(reply.encode("utf-8"))
    except Exception:
        pass
    finally:
        try:
            conn.close()
        except Exception:
            pass


def main():
    # let the gauge take a few samples before answering
    for _ in range(10):
        if GAUGE.ok:
            break
        time.sleep(0.5)
    print("[battery] start  v=%.3f  soc=%d%%  charging=%s"
          % (GAUGE.volt, GAUGE.percent(), GAUGE.charging), flush=True)

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", 8423))
    srv.listen(8)
    while True:
        conn, _addr = srv.accept()
        t = threading.Thread(target=handle, args=(conn,))
        t.daemon = True
        t.start()


if __name__ == "__main__":
    main()
