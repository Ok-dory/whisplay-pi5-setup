#!/usr/bin/env python3
import json, os, socket, threading, time
from http.server import HTTPServer, BaseHTTPRequestHandler
from PIL import Image
from pycoral.utils.edgetpu import make_interpreter
from pycoral.adapters import common, detect

DAEMON = ("127.0.0.1", 18765)
FRAME  = "/home/pi/whisplay-ai-chatbot/data/camera_feed/web_live.jpg"
MODEL  = "/home/pi/coral-models/ssd_mobilenet_v2_coco_quant_postprocess_edgetpu.tflite"
LABELS = "/home/pi/coral-models/coco_labels.txt"
THRESH, PORT = 0.45, 8890

def daemon_request(cmd, payload=None, timeout=3.0):
    data = {"cmd": cmd}
    if payload:
        data.update(payload)
    with socket.create_connection(DAEMON, timeout=timeout) as s:
        s.sendall((json.dumps(data) + "\n").encode())
        line = s.makefile("r").readline().strip()
    return json.loads(line) if line else {"ok": False}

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

latest = {"objects": [], "infer_ms": None, "ts": 0, "error": "starting"}
lock = threading.Lock()

def loop():
    global latest
    while True:
        try:
            daemon_request("start_stream")
            break
        except Exception as e:
            with lock:
                latest = {"objects": [], "error": f"daemon: {e}", "ts": time.time()}
            time.sleep(5)
    last = 0
    last_kick = 0
    while True:
        try:
            m = os.path.getmtime(FRAME)
            if m == last:
                now = time.time()
                # 프레임이 5초 넘게 멈춰 있으면 스트림을 다시 요청 (데몬 재시작 대응)
                if now - m > 5 and now - last_kick > 10:
                    last_kick = now
                    try:
                        daemon_request("start_stream")
                    except Exception:
                        pass
                time.sleep(0.2)
                continue
            last = m
            t_open = time.time()
            img = Image.open(FRAME)
            img.draft("RGB", (640, 480))
            img = img.convert("RGB")
            _, scale = common.set_resized_input(
                interpreter, img.size,
                lambda size: img.resize(size, Image.BILINEAR))
            t_inv = time.time()
            interpreter.invoke()
            t_end = time.time()
            objs = detect.get_objects(interpreter, THRESH, scale)
            res = {
                "objects": [{"label": labels.get(o.id, str(o.id)),
                             "score": round(float(o.score), 2)} for o in objs],
                "infer_ms": round((t_end - t_inv) * 1000, 1),
                "prep_ms": round((t_inv - t_open) * 1000, 1),
                "ts": time.time(), "error": None,
            }
            with lock:
                latest = res
        except Exception as e:
            with lock:
                latest = {"objects": [], "infer_ms": None, "ts": time.time(), "error": str(e)}
            time.sleep(0.5)
        time.sleep(0.05)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        with lock:
            body = json.dumps(latest, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a):
        pass

threading.Thread(target=loop, daemon=True).start()
print(f"coral vision service on 127.0.0.1:{PORT}", flush=True)
HTTPServer(("127.0.0.1", PORT), H).serve_forever()
