#!/usr/bin/env python3
"""Log battery voltage/SOC, CPU temp and throttling every 30s."""
import os, socket, subprocess, time

LOG = "/home/pi/battery_log.csv"


def q(cmd):
    s = socket.create_connection(("127.0.0.1", 8423), 3)
    try:
        s.sendall((cmd + "\n").encode())
        time.sleep(0.3)
        d = s.recv(200).decode()
    finally:
        s.close()
    return d.split(":", 1)[1].strip() if ":" in d else ""


def sh(c):
    try:
        return subprocess.check_output(c, shell=True, text=True).strip()
    except Exception:
        return ""


def main():
    if not os.path.exists(LOG):
        with open(LOG, "w") as f:
            f.write("time,volt,soc,temp,throttled\n")
    while True:
        try:
            v = q("get battery_v")
            s = q("get battery")
            t = sh("vcgencmd measure_temp").replace("temp=", "").replace("'C", "")
            th = sh("vcgencmd get_throttled").replace("throttled=", "")
            with open(LOG, "a") as f:
                f.write("%s,%s,%s,%s,%s\n" % (
                    time.strftime("%Y-%m-%dT%H:%M:%S"), v, s, t, th))
        except Exception:
            pass
        time.sleep(30)


if __name__ == "__main__":
    main()
