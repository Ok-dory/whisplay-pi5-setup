# 라즈베리파이 5 + Whisplay HAT + Coral USB + 카메라
## AI 대화형 비전 디바이스 제작 전체 로드맵

작성일: 2026-08-19 / 대상 구성: RPi 5 (8GB), PiSugar Whisplay HAT, Google Coral USB Accelerator, Raspberry Pi Camera Module

---

## 0. 시작 전에 반드시 알아야 할 3가지

### (1) Coral USB는 "LLM 가속기"가 아닙니다
가장 흔한 오해입니다. Coral Edge TPU는 **8bit 정수(int8)로 양자화된 TFLite 비전 모델 전용** 가속기입니다.

| 하고 싶은 것 | Coral이 도와주나? | 실제 담당 |
|---|---|---|
| LLM(대화 생성) | ❌ 전혀 못 함 | 클라우드 API 또는 Pi5 CPU의 Ollama |
| 음성인식(Whisper) | ❌ 못 함 | Pi5 CPU (faster-whisper) 또는 클라우드 |
| 음성합성(TTS) | ❌ 못 함 | Piper(로컬) 또는 클라우드 |
| **카메라 객체탐지/얼굴인식/분류** | ✅ **10~30배 빠름** | **Coral** |

즉 이 프로젝트에서 Coral의 역할은 **"눈"** 입니다. 카메라 영상에서 실시간으로 "사람 1명, 컵 1개, 노트북 1개"를 뽑아내고, 그 **텍스트 결과를 LLM에게 넘겨주는** 구조가 정답입니다. CPU로 하면 2~5 FPS인 게 Coral을 쓰면 30 FPS 이상 나옵니다.

### (2) Coral의 진짜 난관은 하드웨어가 아니라 파이썬 버전입니다
구글이 Coral 소프트웨어(`pycoral`)를 사실상 방치해서, 공식 패키지는 **Python 3.9까지만** 지원합니다. 그런데 Raspberry Pi OS Bookworm은 Python 3.11, Trixie는 3.13입니다. 이 문제 해결이 6단계의 핵심이고, 커뮤니티 빌드 휠(feranick) 또는 Docker로 우회합니다. **이 단계에서 대부분 포기하니까, 반드시 4단계(챗봇 작동)까지 먼저 끝내고 오세요.**

### (3) 순서를 지키면 중간에 안 막힙니다
각 단계마다 **"여기까지 되면 성공"** 체크포인트가 있습니다. 체크포인트를 통과하지 못한 채 다음 단계로 가면 원인 파악이 불가능해집니다.

```
0단계 준비물 점검
  └ 1단계 OS 설치        ← 반나절
      └ 2단계 Whisplay HAT 구동 (화면+마이크+스피커)   ← 1~2시간  ★첫 성취감
          └ 3단계 카메라 구동                          ← 30분
              └ 4단계 챗봇 클라우드 모드로 첫 대화      ← 2~3시간  ★★진짜 성취감
                  ├ 5단계 하이브리드(로컬 STT/LLM) 구성 ← 반나절
                  └ 6단계 Coral Edge TPU 셋업          ← 반나절~하루 (난관)
                      └ 7단계 비전 서비스 ↔ 챗봇 연동   ← 하루  ★★★완성
                          └ 8단계 자동실행/케이스/튜닝
```

---

## 0단계. 준비물 점검 (지금 당장 확인)

### 가지고 계신 것
- [x] Raspberry Pi 5 8GB
- [x] PiSugar Whisplay HAT (1.69" IPS LCD 240x280, 듀얼 마이크, 스피커, 버튼, RGB LED, WM8960 코덱)
- [x] Google Coral USB Accelerator
- [x] Raspberry Pi Camera Module

### 추가로 꼭 필요한 것 (없으면 진행 불가/불안정)

1. **공식 27W USB-C 전원 어댑터 (5V/5A)** — 필수입니다.
   Pi 5 자체가 5A를 요구하는데 Coral USB가 순간 최대 ~900mA를 더 먹습니다. 일반 5V/3A 어댑터를 쓰면 Coral 추론 중에 리부팅되거나 USB가 끊깁니다. 증상이 아주 헷갈리게 나타나니 여기서 아끼지 마세요.

2. **Pi 5용 카메라 케이블 (22핀 0.5mm ↔ 15핀 1.0mm 변환)** — 거의 확실히 필요합니다.
   Pi 4까지는 15핀 넓은 케이블이었는데 **Pi 5는 22핀 좁은 커넥터**로 바뀌었습니다. 카메라 모듈에 들어있는 기본 케이블은 Pi 5에 안 꽂힙니다. "Raspberry Pi 5 Camera Cable" 로 검색해서 구입하세요. (Standard 200mm면 충분)

3. **액티브 쿨러 (Active Cooler)** — 필수에 가깝습니다.
   로컬 Whisper/Ollama를 돌리면 CPU가 지속적으로 100%가 됩니다. 쿨러 없으면 thermal throttling으로 응답이 2배 느려집니다.

4. **USB 3.0 포트용 짧고 굵은 USB-C 케이블** — Coral 동봉 케이블이 얇으면 전압강하가 생깁니다. 반드시 **파란색 USB 3.0 포트**에 연결하세요. (USB 2.0에 꽂으면 속도가 1/5로 떨어집니다)

5. microSD 32GB 이상 (A2 등급 권장) 또는 NVMe SSD + HAT

### 선택 사항
- PiSugar 3 Plus 5000mAh 배터리 (휴대용으로 만들 때. Pi 5 + Coral은 전력을 많이 먹어서 실사용 1~2시간 수준)
- 3D 프린팅 케이스 (whisplay-ai-chatbot 저장소에 도면 있음)

### 조립 시 주의
- Whisplay HAT은 40핀 GPIO 헤더를 **전부 덮습니다**. 카메라는 GPIO가 아니라 별도 **CAM/DISP 커넥터(22핀)** 를 쓰므로 충돌하지 않습니다.
- HAT 장착/탈거는 **반드시 전원 완전 차단 후**에 하세요.
- Coral USB는 추론 중 상당히 뜨거워집니다 (50~60℃). 정상이지만 밀폐 케이스 안에 넣지 마세요.

---

## 1단계. OS 설치 및 기본 설정

### 1-1. 이미지 굽기
Raspberry Pi Imager 실행 → Device: **Raspberry Pi 5** → OS: **Raspberry Pi OS (64-bit)**

> **버전 선택 조언**: Coral 호환성 때문에 **Bookworm (Python 3.11)** 이 가장 안전합니다. Imager의 `Raspberry Pi OS (other)` 안에 구버전이 남아 있으면 Bookworm 64-bit를 고르세요. 최신 Trixie(Python 3.13)로 가도 되지만 Coral 휠 구하기가 조금 더 번거롭습니다. **"쉬운 길"을 원하면 Bookworm.**

`Ctrl+Shift+X` (또는 톱니바퀴)로 미리 설정:
- hostname: `whisplay` (원하는 이름)
- 사용자명/비밀번호 설정
- Wi-Fi SSID/비밀번호 + 국가 `KR`
- **SSH 활성화** (체크 필수 — 나중에 노트북에서 원격 작업)
- 로케일: `Asia/Seoul`, 키보드 `us`

### 1-2. 첫 부팅 후 — Pi에 SSH로 접속하기

```bash
ssh <사용자명>@whisplay.local
```

> ⚠️ **`ssh: Could not resolve hostname whisplay.local` 이 나오면?**
> 아주 흔한 상황입니다. `.local` 주소는 mDNS(Bonjour/Avahi)라는 별도 기능에 의존하는데, 여러 이유로 실패할 수 있습니다. 아래 순서대로 좁혀 나가세요.

#### A. 원인 후보 4가지 (위에서부터 확인)

1. **Pi가 Wi-Fi 접속에 실패했다** — 가장 흔한 원인입니다.
   Imager에서 SSID/비밀번호 오타, 국가코드 미설정, 또는 **5GHz 전용 SSID**(Pi 5는 5GHz를 지원하지만 국가코드 미설정 시 5GHz 대역이 막힙니다)일 때 발생합니다. 이 경우 Pi는 네트워크에 아예 없습니다.
2. **내 PC에 mDNS 지원이 없다**
   - macOS / 최신 리눅스: 기본 지원
   - Windows 10/11: 보통 되지만 안 되면 Apple **Bonjour Print Services** 설치
   - 리눅스: `sudo apt install avahi-daemon libnss-mdns`
3. **PC와 Pi가 다른 네트워크에 있다**
   PC는 유선, Pi는 게스트 Wi-Fi 같은 경우. 공유기의 **"AP 격리 / 무선 분리 / 게스트 네트워크"** 옵션이 켜져 있으면 같은 공유기라도 서로 안 보입니다.
4. **hostname이 다르다**
   Imager에서 이름을 지정하지 않았다면 기본값은 `raspberrypi.local` 입니다.
   ```bash
   ssh <사용자명>@raspberrypi.local
   ```

#### B. 가장 확실한 우회 — IP 주소로 직접 접속

`.local` 이름을 포기하고 IP로 붙는 게 제일 빠릅니다.

```bash
# 방법 1) 공유기 관리 페이지(보통 192.168.0.1 또는 192.168.1.1) 접속
#         → "DHCP 클라이언트 목록" / "연결된 기기"에서 whisplay 또는 raspberrypi 찾기  ← 가장 쉬움

# 방법 2) 네트워크 대역 스캔 (macOS / 리눅스)
ipconfig getifaddr en0 2>/dev/null || hostname -I   # 내 PC의 IP로 대역 확인
nmap -sn 192.168.0.0/24                             # 본인 대역에 맞게 수정

# 방법 3) ARP 테이블에서 라즈베리파이 MAC 접두사 찾기
arp -a | grep -iE "b8:27:eb|dc:a6:32|e4:5f:01|2c:cf:67|d8:3a:dd"
```

찾은 IP로 접속:
```bash
ssh <사용자명>@192.168.0.42     # 예시
```

> 💡 IP가 계속 바뀌는 게 불편하면, 공유기에서 이 MAC 주소에 **고정 IP(DHCP 예약)** 를 걸어두세요. 앞으로의 모든 작업이 편해집니다.

#### C. 네트워크에 Pi가 아예 안 보이면 — 모니터/키보드 직결

micro-HDMI 케이블로 모니터를 붙이고 직접 로그인해 확인합니다. (이게 가장 확실한 진단법입니다)

```bash
hostname -I                      # IP가 나오는가? 비어 있으면 네트워크 미연결
sudo raspi-config                # System Options > Wireless LAN 에서 Wi-Fi 재설정
                                 # Localisation Options > WLAN Country → KR 반드시 설정

sudo systemctl status ssh        # SSH 데몬이 돌고 있는가?
sudo systemctl enable --now ssh  # 꺼져 있으면 활성화

sudo apt install -y avahi-daemon # .local 이름 해석 활성화
sudo systemctl enable --now avahi-daemon
```

> 🔌 **급할 때 최선의 방법: 랜선 직결.** Pi 5의 이더넷 포트를 공유기에 유선으로 꽂으면 Wi-Fi 설정 문제를 통째로 건너뛸 수 있습니다. 초기 셋업만 유선으로 하고 나중에 Wi-Fi를 잡는 걸 추천합니다.

#### D. 최후의 수단 — SD카드 재삽입 후 설정 수정

SD카드를 PC에 꽂으면 `bootfs` 파티션이 보입니다.
- 그 안에 **`ssh` 라는 확장자 없는 빈 파일**을 만들면 SSH가 강제 활성화됩니다.
- `firstrun.sh` 또는 `custom.toml` 안의 Wi-Fi SSID/비밀번호 오타를 확인합니다.
- 그래도 꼬였다면 Imager로 **처음부터 다시 굽는 게 더 빠릅니다** (5분). 이때 Wi-Fi 국가코드 `KR`, SSH 활성화 체크를 빠뜨리지 마세요.

#### 접속에 성공했다면

```bash
sudo apt update && sudo apt full-upgrade -y
sudo rpi-eeprom-update -a      # 부트로더/EEPROM 최신화
sudo reboot
```

### 1-3. 인터페이스 활성화
```bash
sudo raspi-config
```
- `3 Interface Options` → **I2C 활성화**
- `3 Interface Options` → **SPI 활성화**
- `3 Interface Options` → **SSH 활성화** (이미 되어 있으면 통과)
- `6 Advanced Options` → `Expand Filesystem`

재부팅.

### 1-4. 개발 도구 설치
```bash
sudo apt install -y git python3-pip python3-venv build-essential \
                    libatlas-base-dev cmake pkg-config usbutils alsa-utils
```

### ✅ 체크포인트 1
```bash
uname -m            # → aarch64  (반드시 64bit여야 함)
python3 --version   # → 3.11.x (Bookworm) 또는 3.13.x (Trixie) — 기억해 두세요
free -h             # → 8Gi 근처
vcgencmd measure_temp
```

---

## 2단계. Whisplay HAT 드라이버 설치 및 하드웨어 검증

**★ 이 단계가 이 프로젝트의 가장 중요한 기반입니다.** 여기서 화면·마이크·스피커가 전부 확인되어야 4단계가 의미 있습니다.

### 2-1. 드라이버 설치
```bash
cd ~
git clone https://github.com/PiSugar/Whisplay.git --depth 1
cd Whisplay
sudo bash install_driver.sh
sudo reboot
```

이 스크립트가 자동으로 처리하는 것:
- I2C / I2S 버스 활성화
- SPI + LCD 인터페이스 설정
- **WM8960 오디오 코덱 오버레이 컴파일 및 설치** (마이크/스피커의 핵심)
- Python 제어 모듈 `whisplay.py` 배치

### 2-2. 오디오 장치 인식 확인
```bash
aplay -l     # 재생 장치 목록 → wm8960soundcard 가 보여야 함
arecord -l   # 녹음 장치 목록 → wm8960soundcard 가 보여야 함
```
> ⚠️ 여기서 wm8960이 안 보이면 다음으로 넘어가지 마세요. `dmesg | grep -i wm8960` 으로 로그를 보고, `/boot/firmware/config.txt` 에 오버레이가 들어갔는지 확인합니다. 필요하면 `sudo bash script/install_raspberry_pi.sh` 를 직접 실행.

### 2-3. 종합 하드웨어 테스트
```bash
cd ~/Whisplay/example
pip install -r requirements.txt --break-system-packages
bash run_test.sh
```
화면 출력, RGB LED, 버튼, 스피커 재생, 마이크 녹음이 순서대로 테스트됩니다.

### 2-4. 볼륨/게인 조정
```bash
alsamixer          # F6으로 wm8960 선택, Speaker/Headphone 볼륨 올리기
                   # F4(Capture)로 마이크 게인 조정
sudo alsactl store # 설정 저장 (재부팅 후에도 유지)
```

수동 녹음/재생 테스트:
```bash
arecord -D hw:0,0 -f S16_LE -r 16000 -c 2 -d 5 test.wav
aplay test.wav
```

### ✅ 체크포인트 2
- LCD에 이미지/텍스트가 뜬다
- 스피커에서 소리가 난다
- 내 목소리를 녹음해서 다시 들었을 때 알아들을 수 있다 (잡음이 심하면 alsamixer 게인을 낮추세요)
- 버튼을 누르면 반응한다

`run_test.sh` 를 실행할 때는 **반드시 해당 폴더 안에서** 실행하세요. `test.py` 를 상대 경로로 찾기 때문에 다른 위치에서 `bash ~/Whisplay/example/run_test.sh` 하면 `can't open file` 에러가 납니다.

> ⚠️ 테스트 화면의 `Speaker: OK` 는 **ALSA가 에러 없이 재생을 마쳤다**는 뜻일 뿐, 실제로 소리가 났다는 확인이 아닙니다. 반드시 귀로 확인하세요.

---

### 2-5. 실전 트러블슈팅 기록 (실제로 겪은 5가지)

이 단계는 순조롭게 넘어가는 경우가 드뭅니다. 실제 셋업에서 마주친 문제와 해결책을 순서대로 기록해 둡니다.

#### ① `FileNotFoundError: /dev/gpiochip4`

Whisplay 코드가 Pi 5의 GPIO 칩 번호를 `4`로 하드코딩하는데, 최근 커널(6.12.96+)에서 `pinctrl-rp1`이 `gpiochip15` 등으로 이동했습니다.

```bash
sudo apt install -y gpiod
gpiodetect            # [pinctrl-rp1] 인 줄의 번호 확인
```

`runtime/whisplay.py` 의 `_build_rpi_pin_map()` 안에 있는

```python
chip_num = 4 if "Raspberry Pi 5" in PLATFORM_MODEL else 0
```

를 레이블 자동 탐지로 교체하면 커널이 또 바뀌어도 안 깨집니다. (`/sys/bus/gpio/devices/gpiochipN/label` 을 읽어 `rp1` 이 포함된 칩을 찾는 헬퍼 함수 추가)

#### ② `OSError: [Errno 16] Device or resource busy`

다른 오버레이가 Whisplay가 쓸 GPIO를 선점한 경우입니다.

```bash
gpioinfo gpiochip15 | grep -v unused    # consumer= 이름으로 범인 식별
```

실제 사례: SPI 터치스크린 오버레이 `dtoverlay=ads7846,...,penirq=25,...` 가 **GPIO25(RGB LED 빨강, 물리 22번)** 를 `pendown` 으로 점유. `/boot/firmware/config.txt` 에서 해당 줄을 주석 처리하고 재부팅하면 해결됩니다. HDMI 화면 출력(`hdmi_*` 설정)과는 별개라 화면은 그대로 나옵니다.

Whisplay HAT이 쓰는 핀 (물리번호 → BCM):

| 용도 | 물리 핀 | BCM |
|---|---|---|
| RST | 7 | 4 |
| BUTTON | 11 | 17 |
| DC | 13 | 27 |
| 백라이트 | 15 | 22 |
| BLUE | 16 | 23 |
| GREEN | 18 | 24 |
| RED | 22 | 25 |

#### ③ `Ctrl+Z` 로 테스트를 중단하지 말 것

`Ctrl+Z`는 종료가 아니라 **일시정지**입니다. 정지된 프로세스가 SPI/GPIO를 계속 쥐고 있어 다음 실행에서 `busy` 에러를 유발합니다. 반드시 `Ctrl+C` 를 쓰고, 이미 정지시켰다면 `kill %1; pkill -f test.py`.

#### ④ 소리 설정은 표준 WM8960 컨트롤 이름이 안 먹힙니다

이 사운드카드는 **`mic`, `speaker` 두 개의 컨트롤만** 노출합니다. `Speaker`, `Playback`, `Left Output Mixer PCM` 같은 일반적인 WM8960 이름은 존재하지 않습니다.

```bash
amixer -c whisplaysound scontrols        # → 'mic', 'speaker' 뿐
amixer -c whisplaysound contents         # min/max/현재값 확인 (0~100)

amixer -c whisplaysound cset name=speaker 100    # sset 아님, cset name= 형식
amixer -c whisplaysound cset name=mic 80
sudo alsactl store
```

#### ⑤ 화면·소리가 동시에 죽었다면 = 물리 배선을 의심하세요

소프트웨어가 전부 정상인데 SPI(화면)와 I2S(소리)만 죽는 조합은 **접촉 불량 또는 핀 불량**의 전형적인 증상입니다. 판별법:

```bash
# I2S 핀 기능 확인 — 18~21 전부 a2(ALT2)여야 정상
pinctrl get 18-21

# 마이크 녹음으로 I2S 수신 경로 검증
amixer -c whisplaysound cset name=mic 80
arecord -D plughw:CARD=whisplaysound -f S16_LE -r 16000 -c 2 -d 5 /tmp/m.wav
python3 -c "
import wave, audioop, warnings; warnings.filterwarnings('ignore')
w = wave.open('/tmp/m.wav'); d = w.readframes(w.getnframes())
print('최대 진폭:', audioop.max(d,2))"
```

진폭이 100 미만이면 사실상 무음입니다. I2S 신호 분담:

| 물리 핀 | 신호 | 담당 |
|---|---|---|
| 12 (GPIO18) | BCLK | 클럭 |
| 35 (GPIO19) | LRCLK | 프레임 동기 |
| 38 (GPIO20) | PCM_DIN | **마이크** (코덱→Pi) |
| 40 (GPIO21) | PCM_DOUT | **스피커** (Pi→코덱) |

**마이크만 되고 스피커만 안 되면 → 핀 40 계통 문제**로 특정됩니다.

실제 사례에서는 두 가지가 겹쳐 있었습니다:

1. **저품질 적층 헤더** — 액티브 쿨러를 피하려 쓴 GPIO 익스텐더의 접촉 불량으로 SPI(LCD)와 I2S가 모두 사망. 헤더를 교체하니 화면과 마이크가 살아남
2. **Raspberry Pi 5 본체의 GPIO21 불량** — 헤더 교체 후에도 스피커만 무음. Pi 본체를 교체하니 해결

> 💡 액티브 쿨러 때문에 적층 헤더를 쓸 수밖에 없다면, 접점 도금이 제대로 된 제품을 쓰거나 **저프로파일 히트싱크로 바꿔서 직결**하는 편이 훨씬 안정적입니다.

---

## 3단계. 카메라 연결 및 검증

### 3-1. 물리 연결
1. **전원 완전 차단**
2. Pi 5의 **CAM/DISP 0** 또는 **1** 커넥터의 검은 걸쇠를 위로 살짝 당김
3. 22핀 케이블의 **금속 접점이 커넥터 바깥쪽(보드 가장자리 방향)** 을 향하게 삽입 — 방향 틀리면 인식 안 됩니다
4. 걸쇠를 눌러 고정, 카메라 쪽은 15핀(파란 탭이 검은 걸쇠 쪽)

### 3-2. 확인
```bash
rpicam-hello --list-cameras
```
카메라 모델(imx708 / imx219 등)이 나와야 합니다.

```bash
rpicam-hello -t 5000              # 5초 프리뷰
rpicam-still -o ~/test.jpg        # 사진 촬영
rpicam-vid -t 5000 -o ~/test.h264 # 영상 촬영
```

### 3-3. Python(picamera2)에서 확인
```bash
sudo apt install -y python3-picamera2
python3 -c "
from picamera2 import Picamera2
p = Picamera2(); p.start()
import time; time.sleep(2)
p.capture_file('/tmp/py.jpg'); p.stop()
print('OK')
"
```

### ✅ 체크포인트 3
`~/test.jpg` 를 열었을 때 정상적인 사진이 보인다. (SSH라면 `scp` 로 내려받아 확인)

> ⚠️ `no cameras available` → 케이블 방향/삽입 상태를 의심하세요. 90%가 케이블 문제입니다.

---

## 4단계. Whisplay AI 챗봇 — 클라우드 모드로 첫 대화 (★가장 중요)

여기까지 오면 영상 속 기기가 실제로 작동합니다. **먼저 클라우드 API로 확실히 작동시키고**, 그 다음에 로컬로 내리는 게 정석입니다. 처음부터 오프라인으로 가면 "설정이 틀린 건지 모델이 느린 건지" 구분이 안 됩니다.

### 4-1. 설치
```bash
cd ~
git clone https://github.com/PiSugar/whisplay-ai-chatbot.git
cd whisplay-ai-chatbot
bash install_dependencies.sh
source ~/.bashrc
```
Node.js, TypeScript, Python 의존성이 한 번에 설치됩니다. 10~20분 걸립니다.

### 4-2. 설정 마법사
```bash
whisplay configure
```
대화형으로 `.env` 파일이 만들어집니다. **1차 목표: 한국어로 잘 되고 빠른 조합**

| 항목 | 처음 권장값 | 이유 |
|---|---|---|
| `ASR_SERVER` | `openai` | 한국어 음성인식 정확도 최상, 설정 간단 |
| `LLM_SERVER` | `gemini` 또는 `openai` | Gemini 2.5 Flash가 빠르고 저렴 |
| `TTS_SERVER` | `gemini` 또는 `openai` | **한국어 TTS는 클라우드가 압도적으로 낫습니다** |
| `VISION_SERVER` | `gemini` | 카메라 이미지 이해 |

`.env` 직접 편집 (`nano .env`) 시 핵심 항목:
```bash
ASR_SERVER=openai
OPENAI_API_KEY=sk-...

LLM_SERVER=gemini
GEMINI_API_KEY=...
GEMINI_MODEL=gemini-2.5-flash
SYSTEM_PROMPT=너는 한국어로 짧고 친근하게 대답하는 탁상형 AI 비서야. 답변은 3문장 이내로.

TTS_SERVER=gemini
GEMINI_TTS_LANGUAGE_CODE=ko-KR

# 카메라 (7단계에서 다시 조정)
ENABLE_CAMERA=true
USE_CAPTURED_IMAGE_IN_CHAT=true
VISION_SERVER=gemini

# 오디오
INITIAL_VOLUME_PERCENT=80
# ALSA_INPUT_DEVICE / ALSA_OUTPUT_DEVICE 는 자동감지 실패 시에만 지정

# 웨이크워드 ("헤이 자비스" 없이 버튼으로 시작하려면 false)
WAKE_WORD_ENABLED=false
```

### 4-3. 빌드 & 실행
```bash
bash build.sh
bash run_chatbot.sh
```

### 4-4. 웨이크워드 켜기 (선택)
openWakeWord 기반입니다. 기본 제공 웨이크워드는 영어(`hey jarvis`, `alexa` 등)입니다. 한국어 웨이크워드는 직접 학습시키거나 Picovoice Porcupine 커스텀 키워드를 쓰는 게 현실적입니다.
```bash
WAKE_WORD_ENABLED=true
WAKE_WORDS=hey_jarvis
WAKE_WORD_THRESHOLD=0.5
WAKE_WORD_IDLE_TIMEOUT_SEC=30
```

### ✅ 체크포인트 4 (여기가 1차 완성)
버튼을 누르고 한국어로 말하면 → 화면에 인식된 문장이 뜨고 → 스피커로 한국어 답변이 나온다.
"지금 뭐가 보여?" 라고 물으면 카메라 사진을 찍어 설명한다.

**이 시점에서 한 번 저장(백업)해 두세요:**
```bash
cp ~/whisplay-ai-chatbot/.env ~/env.cloud.bak
```

---

### 4-5. 실전 설정 기록 — OpenRouter 단독 구성 (검증 완료)

OpenRouter 키 하나만으로 LLM + 음성인식을 모두 처리하고, TTS만 로컬로 돌리는 구성입니다. 실제로 동작을 확인한 `.env` 입니다.

```bash
# ---------- LLM: OpenRouter ----------
LLM_SERVER=openrouter
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_LLM_MODEL=google/gemini-2.5-flash
OPENROUTER_ENABLE_TOOLS=true
OPENROUTER_USE_STREAM=true
OPENROUTER_MAX_MESSAGES_LENGTH=20
SYSTEM_PROMPT=너는 한국어로 짧고 친근하게 대답하는 탁상형 AI 비서야. 답변은 3문장 이내로 간결하게 해줘.

# ---------- STT: OpenRouter (OpenAI 호환 엔드포인트 재활용) ----------
ASR_SERVER=openai
OPENAI_API_KEY=sk-or-v1-...          # OpenRouter 키를 그대로 사용
OPENAI_API_BASE_URL=https://openrouter.ai/api/v1
OPENAI_ASR_MODEL=openai/whisper-large-v3

# ---------- TTS: espeak-ng (로컬, 무료) ----------
TTS_SERVER=espeak-ng
ESPEAK_NG_VOICE=ko
ESPEAK_NG_SPEED=150
ESPEAK_NG_AMPLITUDE=200              # 최대 200

# ---------- 한글 폰트 (필수) ----------
CUSTOM_FONT_PATH=/usr/share/fonts/truetype/nanum/NanumGothic.ttf

# ---------- 오디오 장치 ----------
ALSA_INPUT_DEVICE=hw:whisplaysound,0
ALSA_OUTPUT_DEVICE=default           # plughw 직접 지정은 busy 에러가 남 (아래 ④ 참고)
INITIAL_VOLUME_PERCENT=100

ENABLE_CAMERA=false
WAKE_WORD_ENABLED=false
```

`ASR_SERVER=openai` + `OPENAI_API_BASE_URL` 조합이 핵심입니다. OpenRouter의 `/api/v1/audio/transcriptions` 가 OpenAI 호환이라 이 우회가 실제로 동작합니다. 단독 검증:

```bash
KEY=$(grep '^OPENROUTER_API_KEY=' .env | cut -d= -f2-)
arecord -D plughw:CARD=whisplaysound,0 -f S16_LE -r 16000 -c 2 -d 5 /tmp/say.wav
curl -s https://openrouter.ai/api/v1/audio/transcriptions \
  -H "Authorization: Bearer $KEY" \
  -F file=@/tmp/say.wav -F model=openai/whisper-large-v3 -F language=ko
```

---

### 4-6. 실전 트러블슈팅 기록 (4단계에서 겪은 4가지)

#### ① `ValueError: numpy.dtype size changed` (picamera2 임포트 실패)

`install_dependencies.sh` 가 `~/.local` 에 numpy 2.x를 설치하는데, 시스템의 `simplejpeg` 는 numpy 1.x로 빌드돼 있어 ABI가 깨집니다.

```bash
pip3 install "numpy<2" --break-system-packages
python3 -c "import simplejpeg; from picamera2 import Picamera2; print('OK')"
```

> `pip3 uninstall` 도 Bookworm에서는 `--break-system-packages` 가 필요합니다.

#### ② `FileNotFoundError: /dev/gpiochip4` — 두 번째 사본

챗봇은 `whisplay.py` 를 **자체 사본으로** 들고 있습니다. 2-5 ①의 패치를 이 경로에도 적용해야 합니다.

```
/home/pi/Whisplay/runtime/whisplay.py             ← 드라이버 저장소
/home/pi/whisplay-ai-chatbot/python/whisplay.py   ← 챗봇 사본
```

`git pull` 로 업데이트하면 패치가 날아가니, 아래처럼 전체를 한 번에 찾아 패치하는 스크립트를 보관해 두는 게 좋습니다.

```bash
python3 -c "
import glob
print('\n'.join(p for p in glob.glob('/home/pi/**/whisplay.py', recursive=True)
                 if 'node_modules' not in p))"
```

#### ③ 화면에 한글이 ☒☒☒ (두부 현상)

인식·답변은 정상인데 폰트에 한글 글리프가 없는 것뿐입니다.

```bash
sudo apt install -y fonts-nanum
# .env
CUSTOM_FONT_PATH=/usr/share/fonts/truetype/nanum/NanumGothic.ttf
```

#### ④ `Audio playback error: 2` — 재생만 실패

챗봇은 `sox -q <file> -t alsa <ALSA_OUTPUT_DEVICE>` 로 재생합니다. `-q` 때문에 진짜 에러가 숨겨지니 손으로 확인하세요.

```bash
espeak-ng -v ko -w /tmp/tts.wav "테스트"
sox /tmp/tts.wav -t alsa plughw:CARD=whisplaysound,0 ; echo "exit=$?"
sox /tmp/tts.wav -t alsa default ; echo "exit=$?"
```

실제 원인은 `snd_pcm_open error: Device or resource busy` 였습니다. PipeWire/PulseAudio 등 오디오 서버가 카드를 점유하고 있어서 `plughw:` 직접 접근이 막힌 것입니다. **`ALSA_OUTPUT_DEVICE=default`** 로 두면 공유 계층을 거쳐 정상 재생됩니다.

> 음량이 부족하면 `INITIAL_VOLUME_PERCENT=100`, `ESPEAK_NG_AMPLITUDE=200`(최대), 그리고 `amixer -c whisplaysound cset name=speaker 100` 을 함께 올리세요.

#### ⑤ 오디오가 갑자기 죽었을 때 — 재부팅 전에 시도할 것

챗봇이 비정상 종료되면 잔여 프로세스가 코덱을 붙잡아 마이크·스피커가 동시에 무음이 됩니다. 재부팅으로 항상 복구되지만, 그 전에:

```bash
pkill -f run_chatbot; pkill -f chatbot-ui; pkill -f "node.*dist/index"
sleep 2
amixer -c whisplaysound cset name=speaker 100
amixer -c whisplaysound cset name=mic 80
```

챗봇 종료 시에는 `Ctrl+C` 를 **한 번만** 누르고 `Service ended` 가 나올 때까지 기다리세요. 연타하면 프로세스가 남습니다.

---

## 4-7. TTS 고급화 · 카메라 연동 · 자동 실행 (검증 완료)

### ① Supertonic 한국어 TTS (espeak-ng 대체)

espeak-ng는 즉시 되지만 음질이 로봇 같습니다. Supertonic v3는 한국어를 지원하고 CPU만으로 문장당 0.8~2초에 합성되며, 완전 로컬·무료입니다.

```bash
sudo apt install -y git-lfs && git lfs install
cd ~/whisplay-ai-chatbot
git clone --depth 1 https://huggingface.co/Supertone/supertonic-3 assets
ls -lh assets/onnx/    # vector_estimator.onnx 245M, vocoder.onnx 97M 이면 정상
```

`.env`:
```bash
TTS_SERVER=supertonic
SUPERTONIC_LANGUAGE=ko
SUPERTONIC_VOICE_STYLE=F1     # F1~F5(여성), M1~M5(남성)
SUPERTONIC_SPEED=1.05
SUPERTONIC_TOTAL_STEP=5       # 느리면 3으로 낮춤 (음질 약간 손해)
```

챗봇이 기대하는 구조는 `assets/onnx/{tts.json, unicode_indexer.json, duration_predictor.onnx, text_encoder.onnx, vector_estimator.onnx, vocoder.onnx}` 와 `assets/voice_styles/F1.json` 입니다. `Supertone/supertonic-3` 저장소가 정확히 이 구조입니다.

### ② 음량이 작을 때

HAT 스피커가 8Ω 1W라 물리적 한계가 있습니다. 세 군데를 함께 올리세요.

```bash
amixer -c whisplaysound cset name=speaker 100

# sox 재생 시 게인 2.5배 (dist와 src 둘 다 패치)
cd ~/whisplay-ai-chatbot
sed -i 's|"sox", \["-q", filePath|"sox", ["-q", "-v", "2.5", filePath|g' dist/device/audio.js
sed -i 's|"sox", \["-q", filePath|"sox", ["-q", "-v", "2.5", filePath|g' src/device/audio.ts
```

`.env` 에 `INITIAL_VOLUME_PERCENT=100`. 찢어지면 게인을 1.8로 낮춥니다.

### ③ 카메라 연동 (OpenRouter 우회)

OpenRouter는 `VISION_SERVER` 목록에 없지만, ASR과 같은 방식으로 `openai` 를 지정하고 base URL을 돌리면 동작합니다.

```bash
ENABLE_CAMERA=true
USE_CAPTURED_IMAGE_IN_CHAT=true
VISION_SERVER=openai
OPENAI_VISION_MODEL=google/gemini-2.5-flash
```

시작 로그에 `Vision tools added: showCapturedImage, describeImage` 가 떠야 합니다.

**중요 — LLM에게 카메라 존재를 알려야 합니다.** 안 그러면 "저는 볼 수 없어요"라고 답합니다.

```bash
SYSTEM_PROMPT=너는 카메라와 마이크가 달린 한국어 AI 비서야. 사용자가 지금 보이는 것, 눈앞의 상황, 물건에 대해 물으면 반드시 describeImage 도구를 사용해 카메라로 확인한 뒤 대답해. 절대 "볼 수 없다"고 말하지 마. 답변은 3문장 이내로 간결하게.
```

**사용 흐름**: `describeImage` 는 스스로 촬영하지 않고 `getLatestShowedImage()` — **화면에 표시된 최근 사진**을 씁니다. 따라서 **버튼 더블클릭 → 카메라 모드 → 버튼 한 번 눌러 촬영 → 버튼 길게 누르고 질문** 순서로 사용합니다.

### ④ 마이크 점유 충돌 — dsnoop 으로 해결

버튼을 짧게 누르면 앱이 녹음 프로세스를 띄웠다가 바로 죽이는데, kill 신호가 sox의 ALSA 오픈보다 먼저 도착하면 **좀비가 되어 마이크를 영구 점유**합니다. 이후 모든 녹음이 `snd_pcm_open error: Device or resource busy` 로 실패합니다.

두 가지를 함께 적용하면 완전히 해결됩니다.

**(a) 마이크를 공유 가능하게 (`~/.asoundrc`)**

```
pcm.whisplay_in {
    type plug
    slave.pcm {
        type dsnoop
        ipc_key 2048
        slave {
            pcm "hw:whisplaysound,0"
            channels 2
            rate 48000
            format S16_LE
            period_size 1024
            buffer_size 8192
        }
    }
}
```

`.env` 에 `ALSA_INPUT_DEVICE=whisplay_in`.

**(b) kill을 확실하게 (SIGINT → 1초 뒤 SIGKILL)**

`dist/device/audio.js` 와 `src/device/audio.ts` 의 `child.kill("SIGINT");` 다음 줄에 추가:

```js
setTimeout(() => { try { child.kill("SIGKILL"); } catch (e) { } }, 1000);
```

### ④-2 카메라 모드(더블클릭) 버그와 우회 — **중요**

Whisplay HAT의 더블클릭 카메라 모드에는 버그가 있습니다.

**증상**: 더블클릭으로 카메라 모드에 진입하면 LCD가 검게 변하고, 촬영·응답은 정상 동작하지만 **화면이 영구히 검은 상태로 남습니다.** 챗봇을 재시작해야 복구됩니다.

**분석 결과** (실측):
- 카메라 데몬은 정상 — `data/camera_feed/web_live.jpg` 가 계속 갱신됨
- 그리기 경로도 정상 — 챗봇 밖에서 `whisplay.draw_image()` 로 같은 파일을 그리면 잘 표시됨
- 예외도 발생하지 않음 (`except Exception: pass` 를 print로 바꿔 확인)
- `chatbot-ui.py` 는 `if camera_mode: return False` 로 UI 렌더링을 건너뛰는데, 카메라 모드에서 빠져나오지 못해 화면이 검은 채로 고정됨

즉 앱 내부의 렌더링 스레드 문제이며, 사용자 설정으로는 해결되지 않습니다.

**우회 (권장)** — 카메라 모드를 아예 쓰지 않습니다. 비전 도구가 두 개(`showCapturedImage`, `describeImage`) 제공되므로, LLM에게 **촬영 → 해석 순서로 부르라고** 지시하면 더블클릭이 필요 없어집니다.

```bash
SYSTEM_PROMPT=너는 카메라와 마이크가 달린 한국어 AI 비서야. 사용자가 지금 보이는 것이나 눈앞의 상황을 물으면, 먼저 showCapturedImage 도구로 사진을 찍어 표시한 다음 describeImage 도구로 그 사진을 해석해서 대답해. 절대 "볼 수 없다"고 말하지 마. 답변은 3문장 이내로 간결하게.
```

이러면 **버튼 길게 누르고 "지금 뭐가 보여?" 라고 묻기만 하면** 자동으로 촬영·해석됩니다. 촬영된 사진이 화면에 표시되고, 버튼을 한 번 누르면 idle로 돌아갑니다. 화면도 죽지 않습니다.

> `USE_CAPTURED_IMAGE_IN_CHAT=true` 만으로는 안 됩니다. `describeImage` 는 `getLatestShowedImage()` — **화면에 표시된** 사진만 읽기 때문에, 반드시 `showCapturedImage` 가 선행되어야 합니다.

### ④-2-2 ⚠️ 우회만으로는 부족 — 사진이 갱신되지 않는 문제

위 우회를 적용해도 **계속 예전 사진으로만 답합니다.** 이유는 `showCapturedImage` 가 촬영 도구가 아니기 때문입니다.

```js
// dist/config/vision.js
name: "showCapturedImage",
description: "Show the latest captured image",     // 표시만 함
func: async () => { const result = showLatestCapturedImg(); ... }
```

그리고 새 사진이 목록에 추가되는 곳은 **카메라 모드의 촬영 이벤트 한 군데뿐**입니다.

```js
// dist/core/chat-flow/states.js:72
onCameraCapture(() => {
    setLatestCapturedImg(captureImagePath);
    setPendingCapturedImgForChat(captureImagePath);
});
```

즉 카메라 모드가 망가진 이상, 기본 구성으로는 **새 사진을 찍을 방법이 없습니다.**

**해결: `showCapturedImage` 가 표시 전에 직접 촬영하도록 패치**

Python 카메라 데몬이 TCP `127.0.0.1:18765` 에서 JSON 명령을 받습니다 (`{"cmd":"capture","path":"..."}` + 개행 → 한 줄 JSON 응답). Node에서 직접 호출하면 됩니다.

`dist/config/vision.js` 의 `showCapturedImage` 의 `func` 를 아래처럼 교체합니다.

```js
        func: async () => {
            try {
                const net = require("net");
                const nodePath = require("path");
                const fs = require("fs");
                const dir = nodePath.resolve(process.cwd(), "data", "camera");
                fs.mkdirSync(dir, { recursive: true });
                const imgPath = nodePath.join(dir, `shot_${Date.now()}.jpg`);
                await new Promise((resolve, reject) => {
                    const sock = net.createConnection({ host: "127.0.0.1", port: 18765 }, () => {
                        sock.write(JSON.stringify({ cmd: "capture", path: imgPath }) + "\n");
                    });
                    let buf = "";
                    sock.setTimeout(8000);
                    sock.on("data", (d) => { buf += d.toString(); if (buf.includes("\n")) sock.end(); });
                    sock.on("timeout", () => { sock.destroy(); reject(new Error("timeout")); });
                    sock.on("error", reject);
                    sock.on("close", () => {
                        try {
                            const res = JSON.parse((buf.trim().split("\n")[0]) || "{}");
                            if (res.ok) resolve(); else reject(new Error(res.error || "capture failed"));
                        } catch (e) { reject(e); }
                    });
                });
                if (fs.existsSync(imgPath)) {
                    console.log("[Vision] fresh capture:", imgPath);
                    (0, image_1.setLatestCapturedImg)(imgPath);
                    (0, image_1.setPendingCapturedImgForChat)(imgPath);
                }
            }
            catch (e) {
                console.warn("[Vision] fresh capture failed:", e.message);
            }
            const result = (0, image_1.showLatestCapturedImg)();
            return result
                ? `${type_1.ToolReturnTag.Success} Ready to show.`
                : `${type_1.ToolReturnTag.Error} No captured image to display.`;
        },
```

도구 설명도 바꿔주면 LLM이 더 잘 호출합니다.

```js
description: "Take a NEW photo with the device camera right now and display it. Always call this immediately before describeImage so the analysis uses a fresh image.",
```

정상 동작하면 로그에 `[Vision] fresh capture: .../shot_1787....jpg` 가 찍힙니다.

> ⚠️ `dist/` 직접 수정이라 `bash build.sh` 를 다시 돌리면 사라집니다. `src/config/vision.ts` 에도 같은 내용을 반영해 두세요.

### ④-2-3 오토포커스 켜기 (Camera Module 3)

기본 설정은 AF를 안 켜서 사진이 흐릿합니다. `python/camera.py` 의 `_ensure_camera_ready()` 안 `self.picam2.start()` 바로 뒤에 추가하세요.

```python
        try:
            from libcamera import controls
            self.picam2.set_controls({"AfMode": controls.AfModeEnum.Continuous})
        except Exception:
            pass
```

적용 후에는 상자에 인쇄된 제품명 같은 **작은 글자까지 읽어냅니다.** 체감 차이가 큽니다.

> 데몬은 `stdout=DEVNULL` 로 실행되어 이 안의 `print` 는 보이지 않습니다. 결과 품질로 판단하세요.
> 더 선명하게 하려면 촬영 해상도도 올릴 수 있습니다: `WHISPLAY_CAMERA_WIDTH=1280`, `WHISPLAY_CAMERA_HEIGHT=960` (기본 560x480).

### ④-2-4 음성인식 환각(hallucination)

버튼을 누른 뒤 말하기 전 무음 구간에서 Whisper가 없는 문장을 지어냅니다.

```
Transcription result:  - 고속도로에서 폭염이 이어지고 있습니다.  지금 뭐가 보여?
                       └── 실제로 하지 않은 말
```

대응:

- `OPENAI_ASR_MODEL=openai/gpt-4o-mini-transcribe` 로 교체 (환각이 적음)
- **버튼을 누른 직후 바로 말하기** — 무음 구간을 줄이는 게 가장 효과적
- 한국어 정확도가 떨어지면 `openai/whisper-large-v3` 로 복귀

### ④-3 Python 쪽 디버깅 요령

챗봇의 Python UI 프로세스는 stdout이 파이프로 넘어가 **버퍼링되어 `print` 가 안 보입니다.** 디버깅할 때는 버퍼링을 끄세요.

```bash
export PYTHONUNBUFFERED=1
bash run_chatbot.sh
```

그러면 `[Camera] Entering camera mode...`, `[LCD] Initialization finished: 240x280`, `[Socket] Client connected` 같은 내부 로그가 전부 보입니다. 이 한 줄이 원인 추적 시간을 크게 줄여줍니다.

### ④-4 ⚠️ 녹음 프로세스에 SIGKILL을 함부로 보내지 말 것

좀비 sox를 잡겠다고 이런 패치를 넣으면 **안 됩니다**:

```js
setTimeout(() => { child.kill("SIGKILL"); }, 1000);   // 위험
```

Node 문서 경고대로, 자식이 이미 종료된 뒤 `kill()` 을 호출하면 **PID가 재사용되어 무관한 프로세스에 신호가 갈 수 있습니다.** 실제로 화면 색반전 등 원인 불명의 오작동을 유발했습니다. 반드시 종료 여부를 확인하세요.

```js
setTimeout(() => {
  try {
    if (child.exitCode === null && child.signalCode === null) child.kill("SIGKILL");
  } catch (e) { }
}, 1000);
```

> 사실 `~/.asoundrc` 의 dsnoop 설정(④ 참고)만으로 좀비의 실질적 피해는 사라집니다. SIGKILL 패치는 선택 사항입니다.

### ⑤ 부팅 자동 실행

```bash
cd ~/whisplay-ai-chatbot && bash startup.sh
```

서비스 이름은 **`chatbot`** 입니다(`whisplay-chatbot` 아님).

```bash
sudo systemctl stop chatbot       # 수동 실행 전 반드시
sudo systemctl restart chatbot    # .env 수정 후
journalctl -u chatbot -f
```

> `startup.sh` 는 그래픽 인터페이스를 끌지 물어봅니다. headless 기기라면 끄는 게 맞고, 되돌리려면 `sudo systemctl set-default graphical.target`.

### ⑥ 기타 알아둘 것

- `Battery service error: ECONNREFUSED 0.0.0.0:8423` — PiSugar 배터리 서비스가 없어서 나는 경고. 배터리를 안 쓰면 무해합니다.
- `GPU device discovery failed` (onnxruntime) — Pi에 GPU가 없어서 나는 경고. 무해합니다.
- **화면 색반전** — ST7789가 드물게 반전 모드로 넘어갑니다. 챗봇 재시작으로 복구됩니다.
- 챗봇 종료는 `Ctrl+C` **한 번**만. `Service ended` 가 나올 때까지 기다리세요.

---

## 5단계. 하이브리드 구성 (로컬 우선 + 클라우드 폴백)

선택하신 하이브리드 전략입니다. 이 앱은 "자동 폴백"이 내장돼 있지 않으므로, **설정 프로파일을 2벌 만들어 스위치하는 방식**이 가장 실용적입니다.

### 5-1. 로컬 STT: faster-whisper
```bash
cd ~/whisplay-ai-chatbot
pip install faster-whisper --break-system-packages
```
`.env`:
```bash
ASR_SERVER=faster-whisper
FASTER_WHISPER_HOST=localhost
FASTER_WHISPER_PORT=8803
FASTER_WHISPER_MODEL_SIZE_OR_PATH=small     # base=빠름/부정확, small=균형, medium=느림
FASTER_WHISPER_LANGUAGE=ko
```
> Pi 5 (쿨러 있음) 기준 체감: `base` ≈ 1~2초, `small` ≈ 3~5초, `medium` ≈ 10초+. **한국어는 `small` 이상을 권장**합니다.

### 5-2. 로컬 LLM: Ollama
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen3:1.7b          # 한국어 가능한 소형 모델
ollama pull qwen3-vl:2b         # 로컬 비전(이미지 이해)용
```
`.env`:
```bash
LLM_SERVER=ollama
OLLAMA_ENDPOINT=http://localhost:11434
OLLAMA_MODEL=qwen3:1.7b
OLLAMA_ENABLE_TOOLS=true
ENABLE_THINKING=false           # thinking 켜면 매우 느려집니다
SERVE_OLLAMA=true
VISION_SERVER=ollama
OLLAMA_VISION_MODEL=qwen3-vl:2b
```
> 현실적 기대치: 8GB Pi 5에서 1.7B~3B 모델은 **초당 5~10 토큰** 수준입니다. 짧은 대답은 쓸만하고, 긴 설명은 답답합니다. 4B를 넘어가면 실사용이 어렵습니다.

### 5-3. 로컬 TTS: Piper
```bash
sudo apt install -y piper 2>/dev/null || pip install piper-tts --break-system-packages
```
`.env`:
```bash
TTS_SERVER=piper
PIPER_MODEL_PATH=/home/<사용자>/piper/voices/ko_model.onnx
```
> ⚠️ **한국어가 약점입니다.** Piper 공식 음성 목록에 한국어가 없습니다. 커뮤니티 모델(`neurlang/piper-onnx-kss-korean`)을 쓸 수 있지만 품질이 클라우드보다 확실히 떨어집니다.
> **실용적 권장: TTS만은 클라우드(gemini/openai)로 남겨두세요.** TTS는 트래픽이 적어 비용이 거의 안 들고, 체감 품질 차이는 가장 큽니다.

### 5-4. 프로파일 스위칭 스크립트
```bash
cat > ~/switch-mode.sh <<'SH'
#!/bin/bash
# 사용법: ./switch-mode.sh cloud | local
cd ~/whisplay-ai-chatbot
case "$1" in
  cloud) cp ~/env.cloud.bak .env ;;
  local) cp ~/env.local.bak .env ;;
  *) echo "usage: $0 cloud|local"; exit 1 ;;
esac
echo "switched to $1"
SH
chmod +x ~/switch-mode.sh
```

### ✅ 체크포인트 5
`./switch-mode.sh local` 후 인터넷을 끊어도(Wi-Fi off) 대화가 된다. 느리지만 작동한다.

---

## 6단계. Coral USB Edge TPU 셋업 (난관 구간)

**⚠️ 4단계를 반드시 먼저 완료하고 오세요.** 여기서 막혀도 기기는 이미 작동하는 상태여야 합니다.

### 6-1. Edge TPU 런타임 설치 (호스트)
Coral을 **뽑아둔 상태**에서 시작합니다.

```bash
# 저장소 키 등록 (apt-key는 deprecated이므로 keyring 방식)
curl -fsSL https://packages.cloud.google.com/apt/doc/apt-key.gpg \
  | sudo gpg --dearmor -o /usr/share/keyrings/coral-edgetpu.gpg

echo "deb [signed-by=/usr/share/keyrings/coral-edgetpu.gpg] https://packages.cloud.google.com/apt coral-edgetpu-stable main" \
  | sudo tee /etc/apt/sources.list.d/coral-edgetpu.list

sudo apt update
sudo apt install -y libedgetpu1-std     # 처음엔 반드시 std (max는 발열/전류 급증)
```
설치가 끝난 **후에** Coral을 **USB 3.0(파란색) 포트**에 연결합니다.

```bash
lsusb | grep -iE "global unichip|google"
# → "Global Unichip Corp." (미초기화) 또는 "Google Inc." (초기화됨) 이 보이면 정상
```

권한 문제 방지:
```bash
sudo usermod -aG plugdev $USER
# 로그아웃 후 재로그인
```

### 6-2. 파이썬 바인딩 — 여기가 핵심

공식 `pycoral`은 Python 3.9까지만 지원합니다. 세 가지 길이 있습니다.

#### 방법 A (권장): 커뮤니티 빌드 휠 사용
`feranick` 이 최신 Python/TFLite로 재빌드한 휠을 제공합니다.

1. https://github.com/feranick/libedgetpu/releases → **arm64용 `libedgetpu1-std` .deb** 다운로드 후 설치 (위 apt 버전과 충돌하면 이걸로 교체)
2. https://github.com/feranick/TFlite-builds/releases → 내 Python 버전(`cp311`/`cp313`)과 `aarch64` 에 맞는 `tflite_runtime` 휠
3. https://github.com/feranick/pycoral/releases → 같은 Python 버전의 `pycoral` 휠

```bash
python3 -m venv ~/coral-env --system-site-packages
source ~/coral-env/bin/activate

# 아래 파일명은 releases 페이지에서 본인 python 버전(cp311 등)에 맞는 걸로 교체
pip install ./tflite_runtime-*-cp311-cp311-linux_aarch64.whl
pip install ./pycoral-*-cp311-cp311-linux_aarch64.whl
```

> `python3 --version` 이 3.11이면 `cp311`, 3.13이면 `cp313` 파일을 받으세요. 이게 안 맞으면 `not a supported wheel on this platform` 에러가 납니다.

#### 방법 B (확실하지만 무거움): Docker + Debian 10
```bash
sudo apt install -y docker.io
sudo usermod -aG docker $USER   # 재로그인

mkdir ~/coral-docker && cd ~/coral-docker
cat > Dockerfile <<'DOCKER'
FROM debian:10
WORKDIR /home
RUN apt-get update && apt-get install -y git python3-pip python3-dev \
    pkg-config wget usbutils curl gnupg
RUN echo "deb https://packages.cloud.google.com/apt coral-edgetpu-stable main" \
      > /etc/apt/sources.list.d/coral-edgetpu.list && \
    curl https://packages.cloud.google.com/apt/doc/apt-key.gpg | apt-key add - && \
    apt-get update && apt-get install -y python3-pycoral edgetpu-examples
DOCKER

docker build -t coral .
docker run -it --privileged -v /dev/bus/usb:/dev/bus/usb coral /bin/bash
```
> Docker 방식은 확실히 되지만, 카메라(picamera2)와 챗봇을 컨테이너 밖에서 돌려야 해서 **연동이 복잡해집니다**. 방법 A를 먼저 시도하세요.

#### 방법 C (우회): Ultralytics YOLO + tflite-runtime
`pycoral` 없이 `tflite-runtime`만으로 Edge TPU 모델을 돌리는 길입니다. YOLO를 쓸 거면 이게 더 깔끔합니다.
```bash
pip install ultralytics --break-system-packages
```
모델은 **x86 머신(Colab 등)에서** 미리 변환해야 합니다:
```python
from ultralytics import YOLO
YOLO("yolo11n.pt").export(format="edgetpu")
# → yolo11n_full_integer_quant_edgetpu.tflite  (파일명 끝 _edgetpu.tflite 유지 필수)
```
변환된 파일을 Pi로 복사해서 사용합니다.

### 6-3. 동작 검증
```bash
source ~/coral-env/bin/activate
python3 -c "from pycoral.utils.edgetpu import list_edge_tpus; print(list_edge_tpus())"
# → [{'type': 'usb', 'path': '/sys/bus/usb/devices/...'}]  이 나오면 성공
```

샘플 모델로 실제 추론:
```bash
mkdir -p ~/coral-test && cd ~/coral-test
git clone https://github.com/google-coral/pycoral.git --depth 1
cd pycoral
bash examples/install_requirements.sh classify_image.py
python3 examples/classify_image.py \
  --model test_data/mobilenet_v2_1.0_224_inat_bird_quant_edgetpu.tflite \
  --labels test_data/inat_bird_labels.txt \
  --input test_data/parrot.jpg
```
`Ara macao (Scarlet Macaw)` 가 나오고 **추론 시간이 2~5ms** 면 완벽합니다. (50ms 이상이면 TPU가 아니라 CPU로 돌고 있는 것)

### ✅ 체크포인트 6
- `list_edge_tpus()` 가 USB 장치를 반환한다
- 샘플 분류가 **수 ms** 안에 끝난다
- 추론 중 Pi가 리부팅되지 않는다 (리부팅되면 → 전원 어댑터 문제)

---

## 7단계. 비전 서비스 제작 및 챗봇 연동 (★최종 완성)

### 7-1. 아키텍처 (중요한 설계 결정)

```
 [카메라] ──단독점유──> vision_service.py (Python, coral-env)
                            │  Coral로 30fps 객체탐지
                            ├──> /tmp/vision_latest.json   (최신 인식 결과)
                            ├──> /tmp/vision_snapshot.jpg  (최신 프레임)
                            └──> http://localhost:8890/latest  (HTTP API)
                                            ▲
                                            │ 도구 호출 (tool call)
 [마이크] ──> whisplay-ai-chatbot (Node/TS) ─┘
                    │
                    └──> LLM ──> TTS ──> [스피커/LCD]
```

> ⚠️ **가장 흔한 함정**: 챗봇의 `ENABLE_CAMERA=true` 와 비전 서비스가 **동시에 카메라를 열면 충돌**합니다 (`Device or resource busy`).
> **해결: 카메라는 비전 서비스가 단독 점유하고, 챗봇은 `ENABLE_CAMERA=false`로 두고 스냅샷 파일 경로를 받아쓰게 합니다.**

### 7-2. 비전 서비스 코드 (뼈대)

`~/vision_service.py`:
```python
#!/usr/bin/env python3
import json, time, threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from picamera2 import Picamera2
from PIL import Image
from pycoral.utils.edgetpu import make_interpreter
from pycoral.adapters import common, detect

MODEL  = "/home/pi/models/ssd_mobilenet_v2_coco_quant_postprocess_edgetpu.tflite"
LABELS = "/home/pi/models/coco_labels.txt"
SNAP   = "/tmp/vision_snapshot.jpg"
STATE  = "/tmp/vision_latest.json"

labels = {}
with open(LABELS) as f:
    for line in f:
        i, name = line.strip().split(maxsplit=1)
        labels[int(i)] = name

interpreter = make_interpreter(MODEL)
interpreter.allocate_tensors()
iw, ih = common.input_size(interpreter)

latest = {"objects": [], "ts": 0}
lock = threading.Lock()

def loop():
    global latest
    cam = Picamera2()
    cam.configure(cam.create_preview_configuration(main={"size": (640, 480)}))
    cam.start(); time.sleep(2)
    while True:
        frame = cam.capture_array()
        img = Image.fromarray(frame).convert("RGB")
        img.save(SNAP)                          # 챗봇이 쓸 스냅샷
        common.set_resized_input(
            interpreter, img.size,
            lambda size: img.resize(size, Image.LANCZOS))
        t0 = time.time()
        interpreter.invoke()
        objs = detect.get_objects(interpreter, 0.45)
        result = {
            "objects": [
                {"label": labels.get(o.id, str(o.id)), "score": round(o.score, 2)}
                for o in objs
            ],
            "infer_ms": round((time.time() - t0) * 1000, 1),
            "snapshot": SNAP,
            "ts": time.time(),
        }
        with lock:
            latest = result
        with open(STATE, "w") as f:
            json.dump(result, f, ensure_ascii=False)
        time.sleep(0.1)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        with lock:
            body = json.dumps(latest, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a): pass

threading.Thread(target=loop, daemon=True).start()
HTTPServer(("127.0.0.1", 8890), H).serve_forever()
```

모델 다운로드:
```bash
mkdir -p ~/models && cd ~/models
wget https://github.com/google-coral/test_data/raw/master/ssd_mobilenet_v2_coco_quant_postprocess_edgetpu.tflite
wget https://raw.githubusercontent.com/google-coral/test_data/master/coco_labels.txt
```

테스트:
```bash
source ~/coral-env/bin/activate
python3 ~/vision_service.py &
curl -s localhost:8890/latest | python3 -m json.tool
# → {"objects":[{"label":"person","score":0.89}], "infer_ms": 12.4, ...}
```

### 7-3. systemd 서비스로 등록
```bash
sudo tee /etc/systemd/system/vision.service > /dev/null <<'UNIT'
[Unit]
Description=Coral Vision Service
After=network.target

[Service]
Type=simple
User=pi
ExecStart=/home/pi/coral-env/bin/python3 /home/pi/vision_service.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT

sudo systemctl daemon-reload
sudo systemctl enable --now vision
systemctl status vision
```
(`User=pi`, 경로는 실제 사용자명으로 수정)

### 7-4. 챗봇에서 도구로 호출하기

`.env`:
```bash
ENABLE_CAMERA=false                    # 충돌 방지! 카메라는 비전 서비스가 점유
USE_CAPTURED_IMAGE_IN_CHAT=false

HARDNESS_COMMAND_TOOL_ENABLED=true     # LLM이 셸 명령을 도구로 호출 가능
HARDNESS_COMMAND_ALLOW_DANGEROUS=false
HARDNESS_SKILL_TOOL_ENABLED=true       # ./skills 폴더의 스킬 사용
```

`~/whisplay-ai-chatbot/skills/vision/SKILL.md` 같은 형태로 스킬을 하나 만들어 둡니다:
```markdown
---
name: 시야확인
description: 사용자가 "지금 뭐가 보여", "앞에 뭐 있어", "누구 있어" 등 카메라로 보이는 것을 물어볼 때 사용
---

카메라 인식 결과를 얻으려면 다음 명령을 실행한다:
`curl -s localhost:8890/latest`

응답의 objects 배열에 인식된 사물 이름과 신뢰도가 들어 있다.
이 결과를 한국어로 자연스럽게 한 문장으로 설명한다.
더 자세한 설명이 필요하면 /tmp/vision_snapshot.jpg 이미지를 비전 모델에 전달한다.
```

`SYSTEM_PROMPT` 에도 힌트를 넣어주면 호출 성공률이 올라갑니다:
```
SYSTEM_PROMPT=너는 카메라가 달린 한국어 AI 비서다. 사용자가 눈앞의 상황을 물으면 반드시 시야확인 도구를 사용해라. 답변은 3문장 이내.
```

### ✅ 체크포인트 7 (최종)
- "지금 뭐가 보여?" → Coral이 인식한 객체를 한국어로 설명한다
- 응답까지 3초 이내
- `htop`에서 CPU 사용률이 낮게 유지된다 (Coral이 일하는 중이라는 증거)

---

## 8단계. 마무리 — 자동 실행 / 안정화 / 확장

### 부팅 자동 실행
```bash
cd ~/whisplay-ai-chatbot
bash startup.sh
```
비전 서비스는 이미 systemd에 등록됨. 재부팅 후 전원만 넣으면 완제품처럼 동작합니다.

### 안정화 체크
```bash
vcgencmd measure_temp                    # 80℃ 넘으면 쿨링 보강
vcgencmd get_throttled                   # 0x0 이 정상 (0이 아니면 전원 부족)
journalctl -u vision -f                  # 비전 서비스 로그
```

### 확장 아이디어
- **얼굴 인식 출입 인사**: Coral로 얼굴 검출 → 등록된 사람이면 이름 부르며 인사
- **로컬 RAG**: `ENABLE_RAG=true` + Ollama 임베딩 + Qdrant → 내 문서에 대해 질문
- **로컬 메모리**: `MEMORY_ENABLED=true` — 대화 내용을 기억하는 비서
- **음악 재생**: `MUSIC_LIBRARY_DIRS` 설정 → "음악 틀어줘"
- **웹 검색 도구**: `WEB_SEARCH_ENABLED=true` + Tavily API 키
- **웹 대시보드**: `WHISPLAY_WEB_ENABLED=true` → 브라우저에서 카메라/대화 모니터링

---

## 자주 막히는 지점 정리

| 증상 | 원인 | 해결 |
|---|---|---|
| `Could not resolve hostname *.local` | mDNS 미지원 / Pi가 네트워크 미접속 / hostname 다름 | 공유기에서 IP 찾아 직접 접속, 또는 랜선 직결 (1-2단계 참고) |
| SSH `Connection refused` | SSH 데몬 미활성화 | bootfs에 빈 `ssh` 파일 생성 후 재부팅 |
| `FileNotFoundError: /dev/gpiochip4` | 커널이 rp1 칩 번호를 변경 | `gpiodetect` 로 확인 후 whisplay.py 자동탐지 패치 (2-5 ①) |
| GPIO `Device or resource busy` | 다른 오버레이가 핀 선점 | `gpioinfo`로 consumer 확인, config.txt에서 제거 (2-5 ②) |
| amixer 컨트롤 이름을 못 찾음 | 이 카드는 `mic`/`speaker` 2개뿐 | `amixer cset name=speaker 100` 형식 사용 (2-5 ④) |
| 화면·소리가 동시에 무음 | 적층 헤더 접촉 불량 / GPIO 핀 불량 | 헤더 직결 테스트, 마이크 녹음으로 경로 판별 (2-5 ⑤) |
| `no cameras available` | 22핀 케이블 방향/체결 불량 | 케이블 재삽입, Pi 5용 케이블인지 확인 |
| `wm8960` 안 보임 | 드라이버 오버레이 미적용 | `sudo bash Whisplay/script/install_raspberry_pi.sh` 재실행 후 재부팅 |
| 마이크 소리가 찢어짐 | Capture 게인 과다 | `alsamixer` F4에서 게인 낮추고 `sudo alsactl store` |
| Coral 추론 중 Pi 재부팅 | 전원 부족 | 27W(5V/5A) 정품 어댑터 사용, USB 허브 경유 금지 |
| Coral 추론이 50ms 이상 | USB 2.0 포트 / CPU로 폴백 | 파란색 USB 3.0 포트, 모델 파일명이 `_edgetpu.tflite`인지 확인 |
| `not a supported wheel` | Python 버전 불일치 | `python3 --version` 확인 후 `cp311`/`cp313` 맞는 휠 받기 |
| `Device or resource busy`(카메라) | 챗봇과 비전 서비스가 동시 점유 | 챗봇 `ENABLE_CAMERA=false` |
| 로컬 LLM이 너무 느림 | 모델이 큼 / thermal throttle | 1.7B 이하 모델, `ENABLE_THINKING=false`, 쿨러 확인 |
| 한국어 TTS가 어색함 | Piper 한국어 공식 미지원 | TTS만 클라우드(gemini/openai) 사용 권장 |
| 첫 응답이 매우 느림 | 모델 로딩 | 서비스를 상시 구동 상태로 유지(systemd) |

---

## 현실적인 일정표

| 일차 | 작업 | 소요 |
|---|---|---|
| 1일차 | 0~1단계: 부품 확인, 부족분 주문, OS 설치 | 3시간 (+배송 대기) |
| 2일차 | 2~3단계: HAT 드라이버, 오디오/카메라 검증 | 3시간 |
| 3일차 | 4단계: 챗봇 클라우드 모드 첫 대화 ★ | 3시간 |
| 4일차 | 5단계: 하이브리드(로컬 STT/LLM) 구성 | 4시간 |
| 5~6일차 | 6단계: Coral 셋업 (난관) | 4~8시간 |
| 7일차 | 7단계: 비전 서비스 + 연동 ★★ | 5시간 |
| 8일차 | 8단계: 자동실행, 케이스, 튜닝 | 3시간 |

---

## 참고 링크
- whisplay-ai-chatbot: https://github.com/PiSugar/whisplay-ai-chatbot
- Whisplay HAT 드라이버: https://github.com/PiSugar/Whisplay
- PiSugar 공식 문서: https://docs.pisugar.com/docs/product-wiki/whisplay/intro
- Coral 공식 Python 가이드: https://www.coral.ai/docs/edgetpu/tflite-python/
- feranick pycoral (최신 Python 휠): https://github.com/feranick/pycoral/releases
- feranick libedgetpu: https://github.com/feranick/libedgetpu/releases
- feranick tflite-runtime: https://github.com/feranick/TFlite-builds/releases
- Ultralytics Coral 가이드: https://docs.ultralytics.com/guides/coral-edge-tpu-on-raspberry-pi
