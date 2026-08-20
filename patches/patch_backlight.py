#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add idle backlight dimming to chatbot-ui.py (idempotent)."""
import ast, io, os, re, shutil, sys

TARGET = os.path.expanduser("~/whisplay-ai-chatbot/python/chatbot-ui.py")

BLOCK = '''
# === backlight power management (added) ===
import os as _bl_os, time as _bl_time, threading as _bl_threading


class _BacklightMgr(object):
    """Dim the LCD after a period with no meaningful screen update."""

    PASSIVE_KEYS = set([
        "battery_level", "battery_color", "wifi_signal_level", "vpn_connected",
        "network_connected", "brightness", "transaction_id", "response",
        "music_progress", "music_duration_ms",
    ])

    def __init__(self):
        self.active = self._envint("LCD_BRIGHTNESS", 70)
        self.idle = self._envint("LCD_IDLE_BRIGHTNESS", 5)
        try:
            self.idle_sec = float(_bl_os.environ.get("LCD_IDLE_SEC", "60"))
        except ValueError:
            self.idle_sec = 60.0
        self.last = _bl_time.time()
        self.dimmed = False
        self.started = False
        self.applied = None
        self.lock = _bl_threading.Lock()

    @staticmethod
    def _envint(name, default):
        try:
            v = int(_bl_os.environ.get(name, str(default)))
        except ValueError:
            return default
        return max(0, min(100, v))

    def _apply(self, level):
        level = int(level)
        if self.applied == level:
            return
        try:
            whisplay.set_backlight(level)
            self.applied = level
        except Exception as e:
            print("[Backlight] set failed:", repr(e), flush=True)

    def _loop(self):
        while True:
            _bl_time.sleep(2)
            try:
                if self.idle_sec <= 0:
                    continue
                with self.lock:
                    need = (not self.dimmed) and (_bl_time.time() - self.last > self.idle_sec)
                    if need:
                        self.dimmed = True
                if need:
                    print("[Backlight] idle -> %d%%" % self.idle, flush=True)
                    self._apply(self.idle)
            except Exception:
                pass

    def start(self):
        with self.lock:
            if self.started:
                return
            self.started = True
        t = _bl_threading.Thread(target=self._loop)
        t.daemon = True
        t.start()
        print("[Backlight] manager on  active=%d%% idle=%d%% after=%ss"
              % (self.active, self.idle, self.idle_sec), flush=True)

    def on_message(self, content):
        self.start()
        try:
            keys = set(k for k, v in content.items() if v is not None)
        except Exception:
            return
        if not (keys - self.PASSIVE_KEYS):
            return
        with self.lock:
            self.last = _bl_time.time()
            was = self.dimmed
            self.dimmed = False
        if was:
            print("[Backlight] wake -> %d%%" % self.active, flush=True)
        self._apply(self.active)

    def on_brightness_request(self, value):
        with self.lock:
            dim = self.dimmed
        if not dim:
            self._apply(self.active)


BACKLIGHT = _BacklightMgr()
# === end backlight power management ===
'''

OLD_BRIGHT = re.compile(
    r"(?P<i>[ \t]*)if brightness:\n[ \t]*whisplay\.set_backlight\(brightness\)\n")

NEW_BRIGHT = ("{i}BACKLIGHT.on_message(content)\n"
              "{i}if brightness:\n"
              "{i}    BACKLIGHT.on_brightness_request(brightness)\n")


def main():
    if not os.path.exists(TARGET):
        print("ERROR: not found:", TARGET)
        return 1
    with io.open(TARGET, encoding="utf-8") as f:
        src = f.read()

    if "_BacklightMgr" in src:
        print("already patched - nothing to do")
        return 0

    # 1) insert the manager before the first top-level class
    m = re.search(r"^class ", src, re.M)
    if m:
        src = src[:m.start()] + BLOCK.lstrip("\n") + "\n\n" + src[m.start():]
        print("[1/3] manager inserted before first top-level class")
    else:
        print("ERROR: no top-level class found - aborting")
        return 1

    # 2) route brightness through the manager
    src, n = OLD_BRIGHT.subn(lambda mo: NEW_BRIGHT.format(i=mo.group("i")), src)
    if n != 1:
        print("ERROR: expected 1 'if brightness:' block, found", n)
        return 1
    print("[2/3] brightness handler rerouted")

    # 3) startup splash should use the configured level, not hardcoded 100
    src, n2 = re.subn(r"whisplay\.set_backlight\(100\)",
                      'whisplay.set_backlight(int(os.environ.get("LCD_BRIGHTNESS", "70")))',
                      src)
    print("[3/3] startup backlight calls replaced:", n2)

    ast.parse(src)
    shutil.copyfile(TARGET, TARGET + ".bak")
    with io.open(TARGET, "w", encoding="utf-8") as f:
        f.write(src)
    print("OK - patched, backup at", TARGET + ".bak")
    return 0


if __name__ == "__main__":
    sys.exit(main())
