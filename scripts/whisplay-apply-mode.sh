#!/bin/bash
# 챗봇 프로파일(cloud|offline)을 적용한다. ollama 수명주기까지 함께 관리.
set -u
MODE="${1:-}"
TARGET=/home/pi/whisplay-ai-chatbot/.env
STATE=/var/lib/whisplay-mode
SRC="/home/pi/env.$MODE"

log() { logger -t whisplay-mode "$*"; echo "[whisplay-mode] $*"; }

case "$MODE" in
  cloud|offline) ;;
  *) echo "사용법: $0 cloud|offline" >&2; exit 1 ;;
esac
[ -f "$SRC" ] || { echo "없는 프로파일: $SRC" >&2; exit 1; }

if [ "$MODE" = offline ]; then
  # 오프라인은 로컬 LLM이 반드시 먼저 준비돼야 한다.
  # chatbot이 ollama보다 먼저 올라오면 첫 질문이 연결 실패로 끝난다.
  log "ollama 기동 중..."
  systemctl start ollama
  ready=0
  for i in $(seq 1 60); do
    if curl -s --max-time 2 -o /dev/null http://127.0.0.1:11434/api/tags; then
      ready=1
      log "ollama 준비 완료 (${i}초)"
      break
    fi
    sleep 1
  done
  [ "$ready" = 1 ] || log "경고: ollama가 60초 내 응답 없음 - 그래도 계속 진행"

  # /api/tags 는 데몬 기동만 알려준다. 모델 가중치는 아직 RAM에 없으므로
  # chatbot이 재시작하는 동안 백그라운드로 미리 적재해 첫 질문 지연을 없앤다.
  if [ "$ready" = 1 ]; then
    MODEL="$(sed -n 's/^OLLAMA_MODEL=//p' "$SRC" | tr -d "\"'" | head -1)"
    if [ -n "$MODEL" ]; then
      log "모델 사전 적재 시작: $MODEL"
      ( curl -s --max-time 180 http://127.0.0.1:11434/api/generate \
          -H 'Content-Type: application/json' \
          -d "{\"model\":\"$MODEL\",\"prompt\":\"hi\",\"stream\":false,\"options\":{\"num_predict\":1}}" \
          -o /dev/null && logger -t whisplay-mode "모델 적재 완료: $MODEL" ) &
    else
      log "경고: env.offline 에서 OLLAMA_MODEL 을 못 찾음 - 사전 적재 생략"
    fi
  fi
fi

cp "$SRC" "$TARGET"
echo "$MODE" > "$STATE"
systemctl restart chatbot
log "$MODE 모드로 전환됨"

if [ "$MODE" = cloud ]; then
  # 클라우드에서는 로컬 LLM이 불필요. RAM 1.8GB와 상시 전력을 회수한다.
  sleep 3
  systemctl stop ollama
  log "ollama 중지 (클라우드 모드)"
fi
