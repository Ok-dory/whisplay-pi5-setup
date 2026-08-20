#!/bin/bash
# 수동 모드 전환. cloud/offline 로 바꾸면 자동 감시기를 멈추고 그 모드에 고정한다.
# auto 를 주면 다시 자동 전환으로 돌아간다.
case "$1" in
  cloud|offline)
    sudo systemctl stop whisplay-mode
    sudo /usr/local/bin/whisplay-apply-mode.sh "$1" || exit 1
    echo "→ $1 모드로 고정됨 (자동 전환 중지)"
    echo "  자동으로 되돌리려면: $0 auto"
    ;;
  auto)
    sudo systemctl start whisplay-mode
    echo "→ 자동 전환 재개 (인터넷 유무에 따라 최대 2분 내 반영)"
    ;;
  *)
    echo "사용법: $0 cloud|offline|auto"
    echo "  현재 모드: $(cat /var/lib/whisplay-mode 2>/dev/null || echo unknown)"
    echo "  자동 전환: $(systemctl is-active whisplay-mode)"
    exit 1
    ;;
esac
echo "로그: journalctl -u chatbot -f"
