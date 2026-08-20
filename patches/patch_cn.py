# -*- coding: utf-8 -*-
import io, os, re, shutil

TARGETS = [
    '/home/pi/whisplay-ai-chatbot/dist/config/local-memory.js',
    '/home/pi/whisplay-ai-chatbot/src/config/local-memory.ts',
]

KO_PROMPT = ("다음 사용자와 비서의 대화를, 나중에 다시 찾아볼 수 있도록 짧은 한국어 기억 요약으로 정리하라. "
             "사용자의 선호, 사실, 결정, 미완료 항목, 중요한 맥락을 남기고 원문을 그대로 옮기지 마라. 80자 이내:")

PAIRS = [
    ("请把下面这段用户与助手的对话整理成可供下次召回使用的简短中文记忆摘要。"
     "保留用户偏好、事实、决定、未完成事项和重要上下文；不要逐字复述原文；80字以内：", KO_PROMPT),
    ("未命名对话", "제목 없는 대화"),
    ("历史对话《", "이전 대화 「"),
    ("》（", "」 ("),
    ("）摘要: ", ") 요약: "),
    ("可能相关的历史对话记忆：", "관련 있을 수 있는 이전 대화 기억:"),
]

CJK = re.compile(u'[一-鿿　-〿＀-￯]')

for path in TARGETS:
    if not os.path.exists(path):
        print('%-18s : 파일 없음' % os.path.basename(path))
        continue
    s = io.open(path, encoding='utf-8').read()
    orig = s
    report = []
    for old, new in PAIRS:
        n = s.count(old)
        if n:
            s = s.replace(old, new)
        report.append(n)
    # 생성 중 안내 문구는 길이가 들쭉날쭉해 정규식으로 처리
    s, n_fb = re.subn(u'"这[^"]*"', u'"요약 생성 중"', s)
    report.append(n_fb)

    if s == orig:
        print('%-18s : 바꿀 것 없음' % os.path.basename(path))
        continue
    shutil.copyfile(path, path + '.bak-cn')
    io.open(path, 'w', encoding='utf-8').write(s)
    print('%-18s : %s (합계 %d곳)' % (os.path.basename(path), report, sum(report)))

    left = [(i + 1, l.strip()[:70]) for i, l in enumerate(s.split('\n')) if CJK.search(l)]
    if left:
        print('   ⚠️ 남은 중국어:')
        for ln, t in left[:10]:
            print('     %d: %s' % (ln, t))
    else:
        print('   ✅ 중국어 없음')
