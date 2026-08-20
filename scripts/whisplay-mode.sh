#!/bin/bash
# 인터넷 연결 상태에 따라 챗봇 프로파일을 자동 전환
STATE=/var/lib/whisplay-mode
APPLY=/usr/local/bin/whisplay-apply-mode.sh
NEED=2          # 연속 2회 같은 상태여야 전환 (깜빡임 방지)
streak=0; last=""

while true; do
  if curl -s --max-time 5 -o /dev/null https://openrouter.ai/api/v1/models; then
    want=cloud
  else
    want=offline
  fi

  if [ "$want" = "$last" ]; then streak=$((streak+1)); else streak=1; last="$want"; fi
  now=$(cat "$STATE" 2>/dev/null || echo unknown)

  need_apply=0
  [ "$want" != "$now" ] && need_apply=1
  # 자가 치유: 오프라인 모드인데 ollama가 죽어 있으면 (부팅 직후 포함) 다시 세운다
  if [ "$want" = offline ] && ! systemctl is-active --quiet ollama; then
    need_apply=1
  fi

  if [ "$streak" -ge "$NEED" ] && [ "$need_apply" = 1 ]; then
    "$APPLY" "$want"
  fi

  sleep 60
done
