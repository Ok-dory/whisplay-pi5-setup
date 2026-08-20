#!/bin/bash
# 인터넷 연결 상태에 따라 챗봇 프로파일을 자동 전환
TARGET=/home/pi/whisplay-ai-chatbot/.env
STATE=/var/lib/whisplay-mode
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

  if [ "$streak" -ge "$NEED" ] && [ "$want" != "$now" ]; then
    cp "/home/pi/env.$want" "$TARGET"
    echo "$want" > "$STATE"
    logger -t whisplay-mode "switched to $want"
    systemctl restart chatbot
  fi
  sleep 60
done
