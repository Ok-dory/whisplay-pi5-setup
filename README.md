# Whisplay Pi5 AI Device

라즈베리파이 5 + PiSugar Whisplay HAT + Camera Module 3 으로 만든
한국어 음성 대화 + 시각 인식 AI 디바이스 설정 기록.

버튼을 길게 누르고 말하면 대답하고, "지금 뭐가 보여?" 라고 물으면
카메라로 찍어서 설명한다. 전원만 꽂으면 자동 실행.

## 하드웨어

- Raspberry Pi 5 (8GB)
- PiSugar Whisplay HAT — 1.69" ST7789 LCD, WM8960 코덱, 듀얼 마이크, 스피커, 버튼, RGB LED
- Raspberry Pi Camera Module 3 (imx708) + **Pi 5용 22핀 케이블**
- 27W(5V/5A) USB-C 어댑터, 액티브 쿨러

## 소프트웨어 구성

| 기능 | 사용처 | 비용 |
|---|---|---|
| 음성인식 (STT) | OpenRouter (whisper / gpt-4o-mini-transcribe) | 유료 |
| 대화 (LLM) | OpenRouter (google/gemini-2.5-flash) | 유료 |
| 음성합성 (TTS) | Supertonic v3 (로컬 ONNX, 한국어) | 무료 |
| 시각 인식 | OpenRouter (OpenAI 호환 경로) | 유료 |

기반 프로젝트: [PiSugar/whisplay-ai-chatbot](https://github.com/PiSugar/whisplay-ai-chatbot) (GPL-3.0)

## 설치 순서

1. Raspberry Pi OS **Bookworm 64-bit** 설치 (Coral 호환성 고려)
2. [PiSugar/Whisplay](https://github.com/PiSugar/Whisplay) 드라이버 설치
3. 카메라 연결 및 `rpicam-hello --list-cameras` 확인
4. `whisplay-ai-chatbot` 설치 → `env.template` 을 `.env` 로 복사하고 API 키 입력
5. `patches/` 의 파일들을 적용 (아래 참고)
6. `bash startup.sh` 로 부팅 자동 실행 등록 (서비스명: `chatbot`)

## patches/

기본 저장소를 그대로 쓰면 동작하지 않아 직접 수정한 파일들.

| 파일 | 대상 경로 | 이유 |
|---|---|---|
| `whisplay.py` | `Whisplay/runtime/`, `whisplay-ai-chatbot/python/` | 커널 업데이트로 `pinctrl-rp1` 이 gpiochip4 → 15 로 이동. 레이블로 자동 탐지하도록 수정 |
| `camera.py` | `whisplay-ai-chatbot/python/` | Camera Module 3 오토포커스(`AfMode=Continuous`) 활성화 |
| `vision.js` | `whisplay-ai-chatbot/dist/config/` | `showCapturedImage` 가 촬영을 안 해서 항상 옛날 사진을 반환. 카메라 데몬(127.0.0.1:18765)에 촬영 명령을 보내도록 수정 |
| `asoundrc` | `~/.asoundrc` | dsnoop 으로 마이크 공유. 좀비 sox 프로세스가 장치를 독점하는 문제 해결 |

> `vision.js` 는 `dist/` 직접 수정이므로 `bash build.sh` 실행 시 사라진다.

## 알려진 문제

- **버튼 더블클릭(카메라 모드)을 쓰지 말 것** — LCD가 검은 화면으로 죽는다. 챗봇 재시작으로 복구.
  대신 시스템 프롬프트로 `showCapturedImage` → `describeImage` 순서를 지시해 우회했다.
- 짧은 버튼 입력이 겹치면 sox 녹음 프로세스가 좀비로 남는다. dsnoop 설정으로 실질적 피해는 없다.
- 음성인식이 무음 구간에서 없는 문장을 지어낼 때가 있다. 버튼 누른 직후 바로 말하면 줄어든다.

## 삽질 기록

Pi 5 본체 GPIO21 불량 / 저품질 적층 헤더 접촉 불량 / ads7846 터치 오버레이의 GPIO25 점유 /
WM8960 커스텀 믹서(`amixer cset name=speaker`) / numpy 2.x ABI 충돌로 picamera2 임포트 실패 /
PipeWire의 오디오 장치 독점 → `ALSA_OUTPUT_DEVICE=default`

자세한 원인 분석과 해결 코드는 `pi5-ai-device-guide.md` 참고.
