#!/bin/bash
case "$1" in
  cloud)   cp ~/env.cloud   ~/whisplay-ai-chatbot/.env ;;
  offline) cp ~/env.offline ~/whisplay-ai-chatbot/.env ;;
  *) echo "사용법: $0 cloud|offline"; exit 1 ;;
esac
sudo systemctl restart chatbot
echo "→ $1 모드로 전환됨. 로그: journalctl -u chatbot -f"
