# -*- coding: utf-8 -*-
import io, os, shutil

BASE = '/home/pi/whisplay-ai-chatbot'
TARGETS = [
    BASE + '/dist/core/chat-flow/states.js',
    BASE + '/src/core/chat-flow/states.ts',
]

GUARD = 'process.env.DISABLE_CAMERA_MODE !== "true"'

PAIRS = [
    # 1) 더블클릭 콜백 등록 자체를 막는다
    ('if (ctx.enableCamera) {',
     'if (ctx.enableCamera && ' + GUARD + ') {'),
    # 2) 안내 문구에서 double click 안내를 뺀다
    ('${ctx.enableCamera ? ",\\ndouble click to launch camera" : ""}',
     '${(ctx.enableCamera && ' + GUARD + ') ? ",\\ndouble click to launch camera" : ""}'),
]

for path in TARGETS:
    if not os.path.exists(path):
        print('%-14s : 파일 없음' % os.path.basename(path))
        continue
    s = io.open(path, encoding='utf-8').read()
    if 'DISABLE_CAMERA_MODE' in s:
        print('%-14s : 이미 패치됨' % os.path.basename(path))
        continue
    hits = []
    for old, new in PAIRS:
        n = s.count(old)
        hits.append(n)
        if n:
            s = s.replace(old, new)
    if not any(hits):
        print('%-14s : 대상 문자열을 못 찾음 - 건너뜀' % os.path.basename(path))
        continue
    shutil.copyfile(path, path + '.bak')
    io.open(path, 'w', encoding='utf-8').write(s)
    print('%-14s : 콜백 %d곳, 안내문구 %d곳 패치' % (os.path.basename(path), hits[0], hits[1]))
