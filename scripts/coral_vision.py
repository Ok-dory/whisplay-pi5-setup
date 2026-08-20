#!/usr/bin/env python3
"""On-demand Coral Edge TPU object detection.

Captures a frame from the whisplay camera daemon only when queried,
so the camera, TPU and CPU stay idle the rest of the time.
"""
import json
import os
import socket
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler

from PIL import Image
from pycoral.adapters import common, detect
from pycoral.utils.edgetpu import make_interpreter

DAEMON = ("127.0.0.1", 18765)
SHOT = "/tmp/coral_shot.jpg"
MODEL = "/home/pi/coral-models/ssd_mobilenet_v2_coco_quant_postprocess_edgetpu.tflite"
LABELS = "/home/pi/coral-models/coco_labels.txt"
THRESH, PORT = 0.45, 8890
CACHE_SEC = 2.0

labels = {}
with open(LABELS) as f:
    _lines = [l.strip() for l in f if l.strip()]
for _i, _line in enumerate(_lines):
    _p = _line.split(maxsplit=1)
    if _p[0].isdigit() and len(_p) > 1:
        labels[int(_p[0])] = _p[1]
    else:
        labels[_i] = _line

interpreter = make_interpreter(MODEL)
interpreter.allocate_tensors()

lock = threading.Lock()
cache = {"objects": [], "ts": 0.0, "error": "not queried yet"}


def daemon_request(cmd, payload=None, timeout=8.0):
    data = {"cmd": cmd}
    if payload:
        data.update(payload)
    with socket.create_connection(DAEMON, timeout=timeout) as s:
        s.sendall((json.dumps(data) + "\n").encode())
        line = s.makefile("r").readline().strip()
    return json.loads(line) if line else {"ok": False, "error": "empty"}


def detect_now():
    t0 = time.time()
    res = daemon_request("capture", {"path": SHOT})
    if not res.get("ok"):
        raise RuntimeError("capture: %s" % res.get("error", "unknown"))
    t_cap = time.time()

    img = Image.open(SHOT)
    img.draft("RGB", (640, 480))
    img = img.convert("RGB")
    _, scale = common.set_resized_input(
        interpreter, img.size, lambda s: img.resize(s, Image.BILINEAR))
    t_prep = time.time()
    interpreter.invoke()
    t_end = time.time()
    objs = detect.get_objects(interpreter, THRESH, scale)
    return {
        "objects": [{"label": labels.get(o.id, str(o.id)),
                     "score": round(float(o.score), 2)} for o in objs],
        "capture_ms": round((t_cap - t0) * 1000, 1),
        "prep_ms": round((t_prep - t_cap) * 1000, 1),
        "infer_ms": round((t_end - t_prep) * 1000, 1),
        "ts": time.time(),
        "error": None,
    }


def get_result(force=False):
    with lock:
        age = time.time() - cache.get("ts", 0)
        if not force and cache.get("error") is None and age < CACHE_SEC:
            out = dict(cache)
            out["cached"] = True
            return out
        try:
            res = detect_now()
        except Exception as e:
            res = {"objects": [], "ts": time.time(), "error": str(e)}
        cache.clear()
        cache.update(res)
        out = dict(res)
        out["cached"] = False
        return out


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        force = "force" in (self.path or "")
        body = json.dumps(get_result(force), ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def main():
    print("coral vision (on-demand) on 127.0.0.1:%d" % PORT, flush=True)
    HTTPServer(("127.0.0.1", PORT), H).serve_forever()


if __name__ == "__main__":
    main()
