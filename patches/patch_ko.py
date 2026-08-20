# -*- coding: utf-8 -*-
import io, os, shutil

BASE = '/home/pi/whisplay-ai-chatbot'
TARGETS = [
    BASE + '/dist/core/chat-flow/states.js',
    BASE + '/src/core/chat-flow/states.ts',
]

PAIRS = [
    ('`Long Press the button to say something${', '`버튼을 길게 눌러 말하세요${'),
    ('",\\ndouble click to launch camera"', '",\\n두 번 눌러 카메라 실행"'),
]

for path in TARGETS:
    if not os.path.exists(path):
        print('%-14s : 파일 없음' % os.path.basename(path))
        continue
    s = io.open(path, encoding='utf-8').read()
    if '버튼을 길게 눌러' in s:
        print('%-14s : 이미 한글' % os.path.basename(path))
        continue
    hits = []
    for old, new in PAIRS:
        n = s.count(old)
        hits.append(n)
        if n:
            s = s.replace(old, new)
    if not hits[0]:
        print('%-14s : 안내 문구를 못 찾음' % os.path.basename(path))
        continue
    shutil.copyfile(path, path + '.bak-ko')
    io.open(path, 'w', encoding='utf-8').write(s)
    print('%-14s : 안내문구 %d곳, 카메라문구 %d곳 한글화' % (os.path.basename(path), hits[0], hits[1]))
