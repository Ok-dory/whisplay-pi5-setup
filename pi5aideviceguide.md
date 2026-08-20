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

## 5단계 실전 기록 — 오프라인 구성 검증 완료

클라우드 프로파일을 보존한 채 오프라인 프로파일을 따로 만들어 전환하는 방식입니다.

| 기능 | 클라우드 | 오프라인 |
|---|---|---|
| 음성인식 | OpenRouter Whisper | faster-whisper `small` |
| 대화 | OpenRouter Gemini | Ollama `qwen3:1.7b` |
| 음성합성 | Supertonic | 동일 (원래 로컬) |
| 시야 | 클라우드 비전 + Coral | Coral만 |

### 5-1. faster-whisper

챗봇이 `python/speech-service/faster-whisper-host.py` 를 **시스템 python3** 로 띄워 8803 포트로 통신합니다. venv가 아니라 시스템 파이썬에 설치해야 합니다.

```bash
pip3 install --break-system-packages "numpy<2" flask faster-whisper
python3 -c "import simplejpeg; from picamera2 import Picamera2; print('picamera2 OK')"
```

> `numpy<2` 를 명시적으로 함께 지정하세요. 빠뜨리면 의존성이 numpy 2.x를 끌어와 picamera2가 다시 깨집니다.

**튜닝** — 기본 설정은 느립니다. `faster-whisper-host.py` 에서 두 곳을 고치세요.

```python
cpu_threads=4          # 기본 3 → Pi 5는 코어 4개
...
segments, info = model.transcribe(
    audio_path,
    language=language,
    vad_filter=True,
    beam_size=1        # 추가: 기본 5 → 2~3배 빨라짐
)
```

**실측 (5초 한국어 발화, Pi 5)**

| 모델 | 인식 시간 | 결과 |
|---|---|---|
| `base` | 20~30초 | 부정확 (`'아, 아, 능, 능'`) |
| `small` | **5.7초** | 정확 (`'아.. 안녕.. 안녕..'`) |

한국어는 `small` 이 최소 사양입니다. `base` 는 느리기까지 해서 쓸 이유가 없습니다.

> 무음 구간에서 `다음 영상에서 만나요!` 같은 문장이 나오면 Whisper 환각입니다. `vad_filter=True` 가 크게 줄여줍니다.

### 5-2. Ollama 설치 — 공식 스크립트가 실패합니다

`curl -fsSL https://ollama.com/install.sh | sh` 는 **404로 실패**합니다. 배포 파일이 `.tgz` 에서 `.tar.zst` 로 바뀌었는데 스크립트가 따라가지 못하는 상태입니다.

```bash
sudo apt install -y zstd
cd /tmp
gh release download --repo ollama/ollama --pattern 'ollama-linux-arm64.tar.zst'
sudo tar --zstd -C /usr -xf ollama-linux-arm64.tar.zst
rm -f ollama-linux-arm64.tar.zst      # 1.5GB

sudo useradd -r -s /bin/false -U -m -d /usr/share/ollama ollama 2>/dev/null
sudo tee /etc/systemd/system/ollama.service > /dev/null <<'UNIT'
[Unit]
Description=Ollama Service
After=network-online.target

[Service]
ExecStart=/usr/bin/ollama serve
User=ollama
Group=ollama
Restart=always
RestartSec=3
Environment="HOME=/usr/share/ollama"
Environment="OLLAMA_HOST=127.0.0.1:11434"

[Install]
WantedBy=multi-user.target
UNIT

sudo systemctl daemon-reload && sudo systemctl enable --now ollama
ollama pull qwen3:1.7b
```

### 5-3. ⚠️ `think: false` 가 결정적입니다

qwen3는 기본적으로 사고 과정을 생성합니다. 프롬프트에 `/no_think` 를 넣는 것은 **효과가 없고**, API 파라미터로 꺼야 합니다.

| 설정 | 생성 토큰 | 응답 시간 |
|---|---|---|
| `/no_think` 지시어만 | 169개 | **21초** |
| `"think": false` 파라미터 | **18개** | **2.1초** |

같은 8 tok/s인데 체감이 10배 다릅니다. `.env` 에 `ENABLE_THINKING=false` 를 반드시 넣으세요.

**Pi 5 (8GB) 실측**: `qwen3:1.7b` = 약 8 tok/s, 모델 로딩 0.5초(예열 후). 4B 이상은 3~4 tok/s로 대화가 어렵습니다.

### 5-4. ⚠️ 작은 모델의 도구 호출이 죽는 진짜 원인

**증상**: 오프라인 모드에서 "지금 뭐가 보여?" 라고 물으면 도구를 부르지 않고 **질문을 그대로 되뇝니다.** 로그에는 `functionCalls: []`.

원인을 찾는 데 오래 걸렸습니다. 확인한 사실:

1. 모델은 도구 호출 능력이 있다 — ollama에 직접 요청하면 완벽히 호출
2. 챗봇도 도구를 정상 전달한다 — `tools:` 를 넣어 비스트리밍으로 보냄
3. `.env` 설정도 정상

진범은 `dist/config/llm-config.js` 였습니다.

```js
exports.systemPrompt = `${baseSystemPrompt}${speechFriendlyPrompt}${wakeWordConversationToolPrompt}`;
```

앱이 사용자 프롬프트 **뒤에 영어 지시문 60여 토큰을 덧붙입니다**:

> " Format your replies for spoken text-to-speech. Do not use Markdown formatting that sounds awkward when read aloud, such as tables, code blocks, headings, bullet lists, numbered lists, inline links, footnote markers, or decorative separators. Use natural conversational sentences and plain punctuation instead."

같은 조건에서 A/B 테스트한 결과:

| 시스템 프롬프트 | 도구 호출 |
|---|---|
| 우리 프롬프트만 | ✅ `getVision` 호출 |
| + TTS 지시문 (앱과 동일) | ❌ 호출 없음, 질문을 그대로 되뇜 |

**클라우드 모델은 이 잡음을 무시하지만 1.7B 모델은 못 합니다.** 이건 로컬 LLM 전반에 적용되는 교훈입니다 — 프롬프트에 지시를 많이 넣을수록 작은 모델은 정작 중요한 지시를 놓칩니다.

**해결**: 끌 수 있게 패치합니다 (`dist/config/llm-config.js` 와 `src/config/llm-config.ts` 양쪽).

```js
const speechFriendlyPrompt = (process.env.DISABLE_SPEECH_PROMPT || "").toLowerCase() === "true"
    ? "" : " Format your replies for spoken text-to-speech. ...";
```

오프라인 프로파일에만 `DISABLE_SPEECH_PROMPT=true` 를 넣습니다. 클라우드 모드에서는 원래 목적(TTS 친화 출력)이 유효하니 그대로 둡니다.

### 5-5. 작은 모델을 위한 전용 도구 — `getVision`

`runCommand` 는 설명이 길고("allowlisted", "Break complex tasks into...") 인자가 필요해서 작은 모델이 회피합니다. **인자 없는 전용 도구**를 만들어 주는 편이 훨씬 안정적입니다.

`dist/config/llm-tools.js` 의 `addHardnessCommandTools(pluginTools);` 바로 뒤에 추가:

```js
if ((process.env.CORAL_VISION_TOOL || "").toLowerCase() === "true") {
    const __http = require("http");
    pluginTools.push({
        type: "function",
        function: {
            name: "getVision",
            description: "카메라로 지금 눈앞에 보이는 사물 목록을 가져온다.",
            parameters: { type: "object", properties: {} },
        },
        func: async () => new Promise((resolve) => {
            const req = __http.get("http://127.0.0.1:8890/latest", (res) => {
                let b = "";
                res.on("data", (d) => (b += d));
                res.on("end", () => {
                    try {
                        const j = JSON.parse(b);
                        const names = (j.objects || []).map((o) => o.label);
                        resolve(names.length ? "보이는 사물: " + names.join(", ")
                                             : "보이는 사물이 없습니다.");
                    } catch (e) { resolve("비전 서비스 응답 해석 실패"); }
                });
            });
            req.on("error", () => resolve("비전 서비스에 연결할 수 없습니다."));
            req.setTimeout(3000, () => { req.destroy(); resolve("응답 시간 초과"); });
        }),
    });
    console.log("[LLM-Tools] Added getVision (Coral) tool");
}
```

오프라인 프로파일에서는 `CORAL_VISION_TOOL=true`, `HARDNESS_COMMAND_TOOL_ENABLED=false`, `HARDNESS_SKILL_TOOL_ENABLED=false` 로 **도구 개수를 5개까지 줄입니다.** 작은 모델일수록 도구가 적어야 정확히 고릅니다.

### 5-6. Coral 비전 서비스의 스트림 재요청

`coral_vision.py` 가 `start_stream` 을 시작할 때 한 번만 요청하면, **챗봇 재시작 시 카메라 데몬도 재시작되면서 스트림이 끊깁니다.** 그러면 `web_live.jpg` 가 멈추고 Coral은 낡은 사진만 반복 분석합니다(증상: 계속 "보이는 사물이 없습니다").

프레임이 멈추면 자동으로 다시 요청하도록 합니다.

```python
    last = 0
    last_kick = 0
    while True:
        m = os.path.getmtime(FRAME)
        if m == last:
            now = time.time()
            if now - m > 5 and now - last_kick > 10:
                last_kick = now
                try: daemon_request("start_stream")
                except Exception: pass
            time.sleep(0.2)
            continue
        last = m
```

### 5-7. 프로파일 전환

```bash
cp ~/whisplay-ai-chatbot/.env ~/env.cloud     # 현재(클라우드) 저장
# env.offline 은 위 설정들을 반영해 별도 작성

cat > ~/switch-mode.sh <<'EOF'
#!/bin/bash
case "$1" in
  cloud)   cp ~/env.cloud   ~/whisplay-ai-chatbot/.env ;;
  offline) cp ~/env.offline ~/whisplay-ai-chatbot/.env ;;
  *) echo "사용법: $0 cloud|offline"; exit 1 ;;
esac
sudo systemctl restart chatbot
EOF
chmod +x ~/switch-mode.sh
```

### 5-8. 연결 상태에 따른 자동 모드 전환

휴대용 기기라면 SSH 없이도 전환돼야 합니다. **인터넷 접속 여부를 감지해 프로파일을 자동 교체**하는 서비스를 둡니다.

```bash
sudo tee /usr/local/bin/whisplay-mode.sh > /dev/null <<'EOF'
#!/bin/bash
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
EOF
sudo chmod +x /usr/local/bin/whisplay-mode.sh
```

systemd 서비스로 등록 (root로 실행해야 `systemctl restart` 가 됩니다).

```bash
sudo tee /etc/systemd/system/whisplay-mode.service > /dev/null <<'EOF'
[Unit]
Description=Whisplay cloud/offline auto switcher
After=network.target chatbot.service

[Service]
Type=simple
ExecStart=/usr/local/bin/whisplay-mode.sh
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload && sudo systemctl enable --now whisplay-mode
```

**실측 전환 시간**

| 이벤트 | 전환 완료까지 |
|---|---|
| Wi-Fi 끊김 → offline | **90초** |
| Wi-Fi 복구 → cloud | **90초** |

전환 이력은 `journalctl -t whisplay-mode`, 현재 모드는 `cat /var/lib/whisplay-mode` 로 확인합니다.

> **Wi-Fi를 끄면 SSH도 끊기므로** 테스트는 백그라운드 스크립트로 던져놓고 나중에 로그를 읽는 방식으로 하세요. `systemd-run --unit=modetest /tmp/modetest.sh` 를 쓰면 SSH가 끊겨도 계속 실행됩니다.

### 5-9. ⚠️ 오프라인 시야 기능은 포기하는 게 낫습니다

**결론부터**: 오프라인 모드에서 Coral 탐지 결과를 음성으로 답하게 하는 것은, 로컬 소형 모델로는 안정적으로 되지 않습니다.

시도한 것과 결과:

| 시도 | 결과 |
|---|---|
| 프롬프트에 도구 이름 명시 | 호출 안 함 |
| `speechFriendlyPrompt` 제거 | **1회는 호출 성공** |
| 도구 개수 8개 → 5개로 축소 | 여전히 재호출 안 함 |
| 대화 기록 1초로 초기화 | 매번 호출하나 결과를 못 씀 |
| 도구 반환값을 한국어로 변환 | 그대로 읽기만 함 |
| `qwen3:4b` 로 확대 | 개선 없음 |

마지막 실패 양상이 결정적이었습니다. 모델이 `getVision` 을 호출해 놓고 답변으로 **"getVision을 호출하여 눈앞에 보이는 사물 목록을 확인해보세요"** 라고 사용자에게 되돌려줬습니다. 도구를 부르는 것까지는 하지만, **결과를 받아 다시 문장으로 엮는 2단계 추론**이 안 되는 것입니다.

이건 설정으로 넘을 수 있는 벽이 아니라 소형 모델의 능력 한계입니다. 오프라인은 **대화 전용**으로 두고, 시야 기능은 클라우드 모드에서만 쓰는 게 맞습니다.

```bash
# env.offline
CORAL_VISION_TOOL=false
ENABLE_CAMERA=false
CHAT_HISTORY_RESET_TIME=300
SYSTEM_PROMPT=너는 한국어 AI 비서다. 답변은 2문장 이내로 짧고 자연스럽게 한다. 카메라로 보이는 것에 대해 물으면 '오프라인 모드에서는 눈이 안 보여요. 인터넷에 연결되면 다시 볼 수 있어요' 라고 답한다.
```

> 그래도 오프라인 모드 자체는 충분히 쓸모 있습니다. 인터넷 없이 **음성인식 5.7초 + 대화 8 tok/s + 한국어 음성합성**이 전부 로컬에서 돕니다. 요금이 안 나가고 음성이 외부로 나가지 않으므로, 프라이버시가 걸리는 환경에서는 이쪽이 정답입니다.

### 5-10. 로그 위치 주의

챗봇을 systemd로 돌리면 **journalctl에는 시작 메시지만** 남습니다. 실제 로그는 파일로 갑니다.

```bash
tail -f ~/whisplay-ai-chatbot/chatbot.log
```

도구 등록 여부는 여기서 `[LLM-Tools] Loaded N tool(s)`, `Vision tools added:`, `[HardnessCommand]` 줄로 확인합니다.

### 5-9. 누적 파일 자동 정리

TTS wav와 촬영 사진이 계속 쌓입니다(하루 100회 사용 시 약 100MB). 즉시 삭제는 사용 중인 파일을 건드릴 위험이 있으니 **경과 시간 기준**으로 정리합니다.

```bash
sudo tee /etc/tmpfiles.d/whisplay-cleanup.conf > /dev/null <<'EOF'
e  /home/pi/whisplay-ai-chatbot/data/tts          -    -   -   3d
e  /home/pi/whisplay-ai-chatbot/data/recordings   -    -   -   3d
e  /home/pi/whisplay-ai-chatbot/data/asr          -    -   -   3d
e  /home/pi/whisplay-ai-chatbot/data/camera       -    -   -   7d
EOF
sudo systemd-tmpfiles --clean /etc/tmpfiles.d/whisplay-cleanup.conf
```

`systemd-tmpfiles-clean.timer` 가 매일 자동 실행합니다. `chat_history` 와 `camera_feed` 는 제외하세요(대화 맥락과 실시간 프레임).

> `CLEAN_DATA_FOLDER_ON_START=true` 옵션은 권하지 않습니다. 시작할 때마다 전부 지워서 직전 사진과 대화 맥락까지 날립니다.

---

## 6~7단계 실전 기록 — Coral USB 검증 완료

Raspberry Pi OS **Bookworm / Python 3.11 / Coral USB Accelerator** 조합으로 실제 동작을 확인한 절차입니다. 위 6단계의 일반 안내보다 이쪽이 정확합니다.

### 전원 주의

Coral은 순간 전류가 큽니다. **셋업과 첫 테스트는 반드시 27W 벽 어댑터**로 하세요. 18650 UPS 모듈(X1200 등)의 "5V 5A"는 보드 정격이지 배터리가 그만큼 낸다는 뜻이 아니라, 추론 중 전압 강하로 리부팅이 납니다. UPS를 쓸 때는 **Pi 본체가 아니라 UPS의 USB-C 입력**에 어댑터를 연결해야 배터리도 충전됩니다.

### 6-1. 버전이 맞는 3종 세트

서로 짝이 맞아야 합니다. `pycoral 2.0.3TF2.17.1` 기준:

| 구성 요소 | 저장소 / 태그 | 파일 |
|---|---|---|
| libedgetpu | `feranick/libedgetpu` `16.0TF2.17.1-1` | `libedgetpu1-std_16.0tf2.17.1-1.bookworm_arm64.deb` |
| tflite_runtime | `feranick/TFlite-builds` `v2.17.1` | `tflite_runtime-2.17.1-cp311-cp311-linux_aarch64.whl` |
| pycoral | `feranick/pycoral` `2.0.3TF2.17.1` | `pycoral-2.0.3-cp311-cp311-linux_aarch64.whl` |

`gh` 가 인증돼 있으면 자산 목록 확인과 다운로드가 편합니다.

```bash
gh release view 16.0TF2.17.1-1 --repo feranick/libedgetpu --json assets --jq '.assets[].name'

mkdir -p ~/coral && cd ~/coral
gh release download 16.0TF2.17.1-1 --repo feranick/libedgetpu \
  --pattern 'libedgetpu1-std_16.0tf2.17.1-1.bookworm_arm64.deb'
gh release download v2.17.1 --repo feranick/TFlite-builds \
  --pattern 'tflite_runtime-2.17.1-cp311-cp311-linux_aarch64.whl'
gh release download 2.0.3TF2.17.1 --repo feranick/pycoral \
  --pattern 'pycoral-2.0.3-cp311-cp311-linux_aarch64.whl'
```

> `cp311` 은 Python 3.11 전용입니다. `python3 --version` 과 반드시 일치시키세요.

### 6-2. 설치

Coral을 **뽑아둔 상태**에서 런타임부터 설치합니다.

```bash
cd ~/coral
sudo dpkg -i libedgetpu1-std_16.0tf2.17.1-1.bookworm_arm64.deb
sudo apt-get -f install -y
sudo usermod -aG plugdev $USER          # 재로그인 필요
```

`std` 를 쓰세요. `max` 는 클럭을 올려 발열·전류가 급증합니다.

이제 **파란색 USB 3.0 포트**에 연결:

```bash
lsusb | grep -iE "global unichip|google"
# Bus 002 Device 002: ID 1a6e:089a Global Unichip Corp.   ← 초기화 전
# 첫 추론 후에는 18d1:9302 Google Inc. 로 바뀝니다
```

Python 바인딩은 챗봇 환경과 분리해 venv에 넣습니다.

```bash
python3 -m venv ~/coral-env --system-site-packages
source ~/coral-env/bin/activate
pip install "numpy<2"
pip install ~/coral/tflite_runtime-2.17.1-cp311-cp311-linux_aarch64.whl
pip install ~/coral/pycoral-2.0.3-cp311-cp311-linux_aarch64.whl

python3 -c "from pycoral.utils.edgetpu import list_edge_tpus; print(list_edge_tpus())"
# [{'type': 'usb', 'path': '/sys/bus/usb/devices/2-1'}]
```

### 6-3. 추론 속도 검증

```bash
mkdir -p ~/coral-test && cd ~/coral-test
git clone https://github.com/google-coral/pycoral.git --depth 1
cd pycoral
bash examples/install_requirements.sh classify_image.py
```

> ⚠️ 이 스크립트의 다운로드가 자주 실패합니다 (`curl: (35) Recv failure`). 빠진 파일은 직접 받으세요.
> ```bash
> cd test_data
> wget --tries=5 --waitretry=2 -O mobilenet_v2_1.0_224_inat_bird_quant_edgetpu.tflite \
>   https://raw.githubusercontent.com/google-coral/test_data/master/mobilenet_v2_1.0_224_inat_bird_quant_edgetpu.tflite
> wget --tries=5 --waitretry=2 -O inat_bird_labels.txt \
>   https://raw.githubusercontent.com/google-coral/test_data/master/inat_bird_labels.txt
> ```

```bash
python3 examples/classify_image.py \
  --model test_data/mobilenet_v2_1.0_224_inat_bird_quant_edgetpu.tflite \
  --labels test_data/inat_bird_labels.txt \
  --input test_data/parrot.jpg
```

**실측 결과**: 첫 추론 15.7ms(모델 로딩 포함), 이후 **4.4ms**. CPU 대비 15배 이상. 50ms를 넘으면 CPU 폴백이니 USB 3.0 포트인지, 모델 파일명이 `_edgetpu.tflite` 로 끝나는지 확인하세요.

---

### 7-1. 아키텍처 — 카메라는 한 프로세스만 열 수 있다

whisplay 카메라 데몬이 이미 카메라를 점유하고 있어서, 비전 서비스가 `picamera2` 를 직접 열면 충돌합니다. **데몬이 뿌리는 프레임 파일을 읽는 구조**로 우회합니다.

```
camera.py --daemon  (카메라 단독 소유, TCP 127.0.0.1:18765)
   └─ data/camera_feed/web_live.jpg 를 계속 갱신
          ▲ 읽기
   coral_vision.py  (coral-env, Edge TPU 객체탐지)
          └─ http://127.0.0.1:8890/latest  ← 챗봇이 도구로 조회
```

### 7-2. 탐지 모델

```bash
mkdir -p ~/coral-models && cd ~/coral-models
wget --tries=5 --waitretry=2 -O ssd_mobilenet_v2_coco_quant_postprocess_edgetpu.tflite \
  https://raw.githubusercontent.com/google-coral/test_data/master/ssd_mobilenet_v2_coco_quant_postprocess_edgetpu.tflite
wget --tries=5 --waitretry=2 -O coco_labels.txt \
  https://raw.githubusercontent.com/google-coral/test_data/master/coco_labels.txt
```

> `coco_labels.txt` 는 **번호 없이 이름만 한 줄씩** 들어 있습니다 (`person`, `bicycle`, ...). `int(line.split()[0])` 로 파싱하면 `ValueError` 가 납니다. 줄 번호를 ID로 쓰거나 두 형식을 모두 처리하세요.

### 7-3. `coral_vision.py`

전체 소스는 저장소의 `patches/coral_vision.py` 참고. 성능상 중요한 두 가지:

```python
img = Image.open(FRAME)
img.draft("RGB", (640, 480))     # JPEG 디코딩 단계에서 축소 — 거의 공짜
img = img.convert("RGB")
_, scale = common.set_resized_input(
    interpreter, img.size,
    lambda size: img.resize(size, Image.BILINEAR))   # LANCZOS는 느림
```

**최적화 전후 (1280x960 입력)**

| | 전처리 | 추론 | 합계 |
|---|---|---|---|
| LANCZOS, draft 없음 | ~25ms | 11.7ms | **36.4ms** |
| BILINEAR + draft | **9.0ms** | 11.8ms | **20.8ms** |

추론 자체는 12ms로 동일합니다. 처음에 36ms가 나왔을 때 "TPU가 느리다"고 오해하기 쉬운데, 실제로는 전처리가 병목이었습니다. **반드시 전처리와 추론 시간을 분리해서 측정하세요.**

데몬 연결은 재시도 루프로 감싸야 합니다. 챗봇보다 먼저 뜨면 `start_stream` 이 실패하는데, 그때 스레드가 죽어버리면 systemd도 못 살립니다(HTTP 서버는 살아 있으므로).

### 7-4. systemd 등록

```bash
sudo tee /etc/systemd/system/coral-vision.service > /dev/null <<'UNIT'
[Unit]
Description=Coral Edge TPU Vision Service
After=network.target chatbot.service

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi
ExecStart=/home/pi/coral-env/bin/python3 /home/pi/coral_vision.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT

sudo systemctl daemon-reload
sudo systemctl enable --now coral-vision
curl -s localhost:8890/latest | python3 -m json.tool
```

### 7-5. 챗봇 연동 — 두 갈래 시야

Coral과 클라우드 비전은 성격이 다릅니다. 질문 유형에 따라 나누는 게 최선입니다.

| 질문 | 도구 | 응답 | 비용 |
|---|---|---|---|
| "앞에 누구 있어?", "몇 명이야?" | Coral 로컬 탐지 | 즉시 | 무료 |
| "지금 뭐가 보여?", "이거 뭐야?" | showCapturedImage → describeImage | 3~5초 | 유료 |

```bash
# .env
HARDNESS_COMMAND_TOOL_ENABLED=true
HARDNESS_COMMAND_ALLOW_DANGEROUS=false
HARDNESS_COMMAND_FOREGROUND_TIMEOUT_MS=10000

SYSTEM_PROMPT=너는 카메라와 마이크가 달린 한국어 AI 비서야. 답변은 3문장 이내로 간결하게. [시야 관련 질문 처리법] 1) "앞에 누구 있어", "몇 명이야", "무슨 물건 있어" 처럼 빠른 확인이면 hardness command 도구로 `curl -s localhost:8890/latest` 를 실행해 objects 배열을 읽고 한국어로 답해라. 2) "지금 뭐가 보여", "이거 뭐야", 글자를 읽어달라는 등 자세한 설명이 필요하면 showCapturedImage 로 사진을 찍은 뒤 describeImage 로 해석해라. 절대 "볼 수 없다"고 말하지 마.
```

**검증 결과**

- "앞에 누구 있어?" → "한 명 있어요" (즉시)
- "지금 뭐가 보여?" → 얼굴 특징을 상세히 서술 (3~5초)

프롬프트만으로 두 경로가 정확히 갈렸습니다.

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

## 8단계 실전 기록 — 배터리 · 메모리

### 8-1. X1200 UPS 배터리 잔량을 화면에 표시하기

챗봇은 **PiSugar 배터리 서비스(TCP 8423)** 를 5초마다 조회합니다. PiSugar가 아닌 UPS를 쓰면 계속 `ECONNREFUSED` 가 뜨고 화면 잔량이 100으로 고정됩니다.

Suptronics/Geekworm **X1200** 은 **MAX17040 계열 연료계를 I2C `0x36`** 에 물려 놓았습니다. `i2cdetect -y 1` 에 `36` 이 보이면 이 방법이 통합니다.

```python
sw = lambda v: struct.unpack("<H", struct.pack(">H", v))[0]
v = sw(bus.read_word_data(0x36, 2)) * 1.25 / 1000 / 16   # 전압(V)
c = sw(bus.read_word_data(0x36, 4)) / 256                # 잔량(%)
```

> ⚠️ **QuickStart를 먼저 해야 합니다.** 초기화 전에는 잔량이 `0.1%` 같은 엉터리 값으로 나옵니다. MODE 레지스터(`0x06`)에 `0x4000` 을 쓰면 셀 전압을 기준으로 잔량을 재추정합니다.
> ```python
> bus.write_word_data(0x36, 0x06, sw(0x4000))
> ```
> 실측: QuickStart 전 `3.75V / 0.1%` → 후 `3.81V / 42.4%`

**챗봇 코드를 고칠 필요는 없습니다.** 프로토콜이 아주 단순해서, 8423 포트에서 `get battery` 를 받아 `battery: 68` 로 답하는 서비스만 만들면 됩니다.

```
클라이언트 → "get battery\n"      서버 → "battery: 68\n"
클라이언트 → "get battery_v\n"    서버 → "battery_v: 3.935\n"
```

전체 소스는 저장소의 `patches/battery_service.py` 참고. systemd로 등록할 때 `Before=chatbot.service` 를 넣어 챗봇보다 먼저 뜨게 합니다.

### 8-2. 배터리 데이터 로깅

방전 곡선과 실사용 시간을 알려면 데이터가 필요합니다. 30초마다 전압·잔량·CPU 온도·스로틀 상태를 CSV로 남기는 서비스를 상시 돌립니다(`patches/battery_log.py`).

```bash
awk -F, 'NR>1 && $3!="" {print $1, $2"V", $3"%", $4"C"}' ~/battery_log.csv | tail -20
```

`throttled` 가 `0x0` 이 아니면 전원 부족 신호입니다.

### 8-3. 로컬 메모리 — 사용자를 기억하는 비서

`MEMORY_ENABLED=true` 만 켜면 `searchLocalMemory`, `storeLocalMemory` 두 도구가 붙고 대화가 자동 요약·저장됩니다. 그런데 **기본 상태로는 쓸모가 없습니다.**

실제로 저장된 내용:

```
[Memory] Saved exchange to: 用户不记得自己说过要教什么
[Memory] Saved exchange to: 用户未告知姓名和打算教授的内容
```

요약이 **중국어**로 저장되고, 내용도 "사용자가 말하지 않았다"는 부정 서술뿐입니다. 이런 기록이 쌓이면 검색을 오히려 방해합니다.

두 가지 설정으로 해결됩니다.

```bash
MEMORY_ENABLED=true
MEMORY_AUTO_SAVE=true
MEMORY_SESSION_IDLE_SECONDS=300

# ① 요약 언어와 내용을 강제
MEMORY_SUMMARY_PROMPT_PREFIX=반드시 한국어로만 요약하라. 사용자가 밝힌 사실(이름, 직업, 취향, 계획, 약속 등)을 구체적으로 남기고, 사실이 없으면 빈 문자열을 반환하라. '말하지 않았다' 같은 부정 서술은 절대 기록하지 마라.

# ② 변하지 않는 사실은 검색에 맡기지 말고 고정
MEMORY_PROFILE_TEXT=사용자는 한국어를 쓰는 과학고등학교 수학 교사다.
```

적용 후:

```
[Memory] Saved exchange to: 다음 주에 기하학 수업을 할 예정.
```

**`MEMORY_PROFILE_TEXT` 의 역할이 큽니다.** 이름·직업처럼 안 변하는 정보는 항상 문맥에 포함되므로 검색 없이 즉시 답합니다. 요약·검색은 그날그날의 대화에만 쓰는 게 안정적입니다.

> 저장된 기억을 꺼내려면 **세션이 한 번 끊겨야** 합니다(`MEMORY_SESSION_IDLE_SECONDS` 경과 또는 재시작). 같은 세션 안에서는 그냥 대화 문맥으로 처리됩니다.
>
> 오프라인 모드에는 켜지 마세요. 도구가 2개 늘어나 소형 모델의 도구 선택이 다시 흔들립니다.

### 8-3-2. ⚠️ 요약 프롬프트가 만드는 두 가지 함정

메모리 요약은 **세션 제목·요약·키워드로 동시에** 쓰입니다. 여기 이상한 값이 들어가면 나중에 기억 검색이 통째로 망가집니다.

**함정 ①: "빈 문자열을 반환하라"고 쓰면 그 글자를 씁니다.**

기록할 사실이 없을 때 아무것도 남기지 않으려고 이렇게 썼다가 낭패를 봤습니다.

```
MEMORY_SUMMARY_PROMPT_PREFIX=... 사실이 없으면 빈 문자열을 반환하라. ...
```

결과:

```
[OpenRouter] summary: 빈 문자열
[Memory] Saved exchange to: 빈 문자열
```

진짜 빈 값이 아니라 **"빈 문자열"이라는 다섯 글자**를 출력한 것입니다. memory.json에 이런 세션이 12개 쌓였습니다.

```json
{"title": "빈 문자열", "summary": "빈 문자열",
 "keywords": ["빈 문자열", "오늘 의정부 날씨 알려줘."]}
```

LLM에게 "아무것도 출력하지 마라"를 시키면 십중팔구 그 지시를 글자로 씁니다. 게다가 코드에 빈 값 가드가 없어서(`summaryTextWithLLM`은 받은 문자열을 그대로 반환) 진짜 빈 값을 내게 해도 제목이 빈 채로 저장됩니다. **애초에 접근이 틀렸습니다** — 이 필드는 검색용 제목이므로 항상 채워야 합니다.

**함정 ②: 금지어를 나열하면 같은 뜻을 다른 문장으로 씁니다.**

`'없음', '빈 문자열' 같은 표현은 쓰지 마라`로 고쳤더니 이렇게 나왔습니다.

```
[OpenRouter] summary: 사용자가 밝힌 사실이 없습니다.
```

프롬프트가 여전히 "사용자가 밝힌 사실"을 중심에 두고 있어서, 모델이 그 틀 안에서 부정문을 새로 만들어낸 것입니다. **사실 유무를 판정시키는 구조 자체가 문제**였습니다.

**해결 — 판정을 없애고 형식을 예시로 고정합니다.**

```
MEMORY_SUMMARY_PROMPT_PREFIX=이 대화에 붙일 제목을 한국어 명사구로 15자 이내로 쓰라. 실제 대화에서 언급된 소재를 그대로 사용하라. 문장을 쓰지 말고 명사구만 쓰라. '~입니다', '~습니다', '~없다' 같은 서술형 종결어미를 쓰지 마라. 예시: 의정부 날씨 문의 / 이름 소개 / 기하 수업 준비 / 라즈베리파이 설정 / 인사
```

세 가지가 핵심입니다.

- **"사실"이라는 틀 제거** — 판정할 게 없으면 부정문이 나올 자리도 없습니다
- **명사구 명시 + 서술형 종결어미 금지** — 문장 형태 자체를 차단
- **예시 5개** — 형식 이탈에는 지시보다 예시가 훨씬 잘 듣습니다

결과:

```
옥민석님 환영 인사 / 사용자 성별 확인 / 성별 인지 및 인사 / 성별, 인사, 환율 정보
```

> **교훈**: LLM에게 조건부 침묵을 시키지 마세요. "없으면 X를 출력하라"는 X가 무엇이든 그대로 데이터에 들어옵니다. 항상 유효한 값을 내게 하고, 걸러낼 것이 있으면 코드에서 거르는 편이 안전합니다.

### 8-3-3. 저장은 되는데 기억을 못 하는 경우

memory.json에 분명히 들어 있는데 물어보면 모른다고 합니다.

```
저장: 옥민석님 환영 인사 | keywords: ['옥민석님 환영 인사', '내 이름은 옥민석이야.']
질문: "내 이름이 뭐라고?"  →  "모르겠습니다"  (요약: 이름 모름)
```

**모델이 `searchLocalMemory`를 호출하지 않은 것**입니다. 도구는 등록돼 있습니다(`[Memory] Adding 2 tool(s): searchLocalMemory, storeLocalMemory`). 앞서 `getVision`에서 겪은 것과 같은 패턴 — 도구가 있어도 모델이 쓸 생각을 안 합니다.

시스템 프롬프트에 호출 조건을 명시합니다.

```
사용자가 자기 자신에 대해 묻거나(이름, 나이, 직업, 취향, 계획 등)
'전에 말했잖아', '기억해?' 처럼 과거 대화를 언급하면
반드시 searchLocalMemory 도구를 먼저 호출하고 그 결과를 근거로 답하세요.
모른다고 답하기 전에 반드시 한 번은 검색하세요.
```

마지막 문장이 핵심입니다. "모른다고 답하기 전에 검색하라"가 실패 경로 자체를 막습니다.

### 8-3-4. ⚠️ 요약이 중국어로 나오는 진짜 이유

`MEMORY_SUMMARY_PROMPT_PREFIX`에 "반드시 한국어로만"을 넣어도 가끔 중국어가 나온다면, 원인은 모델이 아니라 **코드에 박힌 기본 프롬프트**입니다.

```js
// dist/config/local-memory.js:23
"请把下面这段用户与助手的对话整理成可供下次召回使用的简短中文记忆摘要。..."
//                                          ^^^^ "짧은 중국어 기억 요약으로 정리하라"
```

프리픽스는 이 문장 **앞에** 붙을 뿐이라, 두 지시가 정면으로 싸웁니다. 프리픽스로 눌러온 것이지 원인을 없앤 게 아니었습니다.

검색 결과 서식도 중국어입니다.

```js
`历史对话《${session.title}》（${date}）摘要: ${session.summary}`
"未命名对话"
`可能相关的历史对话记忆：\n...`
```

전부 한국어로 교체합니다. `dist`와 `src` 양쪽에 적용하세요.

```
이전 대화 「옥민석님 환영 인사」 (2026-08-20) 요약: ...
```

> 오픈소스를 가져다 쓸 때는 **프롬프트가 코드에 하드코딩돼 있는지** 먼저 확인하세요. `.env`로 언어를 바꿨다고 안심하면, 실제로는 두 지시가 충돌하는 상태로 운영하게 됩니다.

### 8-3-5. 여러 사람이 쓰는 기기의 기억

이 메모리에는 **사용자 구분이 없습니다.** 모든 대화가 한 저장소에 섞입니다. A가 "내 이름은 철수야"라고 한 뒤 B가 "내 이름 뭐야?"라고 물으면 철수가 검색됩니다.

사용자가 2~4명 정도라면 별도 화자 식별을 만들 필요는 없고, 프로필 문구로 완화하면 충분합니다.

```
MEMORY_PROFILE_TEXT=이 기기는 여러 사람이 함께 사용하는 공용 AI 비서다. 사용자는 한국어를 쓴다. 특정 개인의 이름이나 정보를 미리 가정하지 마라. 개인적인 내용을 물으면 searchLocalMemory 로 확인하고, 여러 사람의 기록이 섞여 있을 수 있으므로 누구의 이야기인지 확인하라.
```

결과:

```
"내 이름이 뭐야?"
→ "이 기기는 여러 사람이 함께 사용하는 공용 AI 비서이며,
   사용자 중 한 분은 옥민석님입니다. 혹시 옥민석님이신가요?"
```

단정하지 않고 되묻습니다. 공용 기기에서 원하는 동작입니다.

> **반대로 개인 전용 기기라면** 이름처럼 변하지 않는 사실은 `MEMORY_PROFILE_TEXT`에 박아두세요. 도구 호출 없이 항상 알고 지연도 0입니다. 검색은 변하는 것에만 쓰는 게 맞습니다.

### 8-4. 터미널 붙여넣기가 깨질 때

작업이 길어지면 SSH 터미널이 **여러 줄 heredoc 붙여넣기를 중간에 씹습니다.** 파일이 조용히 잘린 채 저장되어, 실행하면 엉뚱한 에러가 납니다(실제로 여러 번 겪었습니다).

증상: 붙여넣은 명령이 화면에서 뒤섞여 보이거나, 스크립트가 시작만 하고 죽음.

대응:

```bash
# 작성한 쪽에서
base64 -w0 script.py

# Pi에서 — 한 줄이라 안 깨짐
echo '<base64문자열>' | base64 -d > ~/script.py
python3 -c "import ast;ast.parse(open('/home/pi/script.py').read());print('문법 OK')"
```

긴 스크립트는 처음부터 이 방식으로 전달하는 편이 시간을 아낍니다.

---

## 9단계 실전 기록 — 배터리 최적화와 모드 정리

휴대 사용을 시작하면 바로 부딪히는 벽입니다. 18650 2000mAh 2병렬(약 14.8Wh)로 돌렸더니 **20분 만에 잔량이 70% 줄었다**는 관측에서 출발했는데, 결론부터 말하면 그 숫자의 상당 부분은 **게이지의 거짓말**이었습니다. 최적화보다 측정 신뢰도 확보가 먼저입니다.

### 9-1. ⚠️ 잔량 표시를 먼저 의심하세요

`battery_log.csv`를 25분치 쌓아서 비교하면 판단이 섭니다.

```
14:36:12,3.561,70      ← 전압 3.561V, 표시 70%
15:01:12,3.471,31      ← 전압 3.471V, 표시 31%
전압:  -0.090V / 25분
표시:  -39%p  / 25분
```

18650의 3.56V → 3.47V 구간은 방전곡선상 **20% 남짓**입니다. 즉 실제 소모는 25분에 20%(총 2~2.5시간)인데 표시는 39%p가 빠졌습니다. 그리고 전압이 거의 안 움직이는 동안에도 **표시값만 분당 1.55%씩 일정하게** 깎였습니다. 이건 방전이 아니라 칩 내부 모델이 배터리와 안 맞는다는 신호입니다.

원인은 MAX17040의 SOC 레지스터입니다. QuickStart만 하고 RCOMP(배터리 특성 보정값)를 맞추지 않으면 추정치가 실제와 무관하게 흘러갑니다.

> **검산 습관**: 용량(Wh) ÷ 관측된 소모시간 = 소비전력(W)을 계산해 보세요. "14.8Wh를 20분에 70%"는 31W가 나오는데, Pi 5는 카메라·Coral을 다 켜도 8W 안팎입니다. 물리적으로 불가능한 수치가 나오면 기기가 아니라 계기를 고쳐야 합니다.

### 9-2. 전압 기반 게이지로 교체

칩의 SOC 레지스터를 버리고 전압만 읽어 방전곡선 테이블로 변환합니다. `battery_service.py`의 핵심부입니다.

```python
# 18650 1S 방전곡선 (경부하 기준)
CURVE = [
    (4.20, 100), (4.15, 97), (4.10, 94), (4.05, 90), (4.00, 86),
    (3.95, 81),  (3.90, 75), (3.85, 69), (3.80, 62), (3.75, 55),
    (3.70, 48),  (3.65, 41), (3.60, 34), (3.55, 27), (3.50, 21),
    (3.45, 15),  (3.40, 10), (3.35, 6),  (3.30, 3),  (3.20, 1), (3.00, 0),
]

def volt_to_soc(v):
    if v >= CURVE[0][0]:  return 100.0
    if v <= CURVE[-1][0]: return 0.0
    for i in range(len(CURVE) - 1):
        v1, s1 = CURVE[i]; v2, s2 = CURVE[i + 1]
        if v2 <= v <= v1:
            return s2 + (v - v2) * (s1 - s2) / (v1 - v2)
    return 0.0
```

전압 읽기는 VCELL 레지스터(0x02)만 쓰며, **바이트 스왑**이 필요합니다.

```python
raw = bus.read_word_data(0x36, 0x02)
raw = ((raw & 0xFF) << 8) | (raw >> 8)
volt = (raw >> 4) * 0.00125
```

노이즈 대책이 두 겹 필요합니다. 로그를 보면 3.541V 사이에 3.496V 같은 값이 튀어나옵니다.

- **중앙값 필터**: 최근 9개 샘플의 median → 스파이크 제거
- **EMA 평활**: `soc = soc*0.85 + s*0.15` → 표시값이 1%씩 떨리지 않음

### 9-3. 충전 중에는 전압을 그대로 믿으면 안 됩니다

충전기를 꽂으면 셀에 전기가 들어가기 전에 **단자 전압부터** 4.1~4.2V로 올라갑니다. 전압 기반 게이지는 이걸 만충으로 읽습니다(실제로 18% → 100%로 튀는 걸 확인했습니다).

X1200은 충전 상태를 I2C로 알려주지 않으므로 추론해야 합니다.

```python
CHG_OFFSET = 0.12     # 충전 중 단자전압이 셀보다 높은 정도
EMA_ALPHA  = 0.016    # 느린 기준선, 2초 샘플에서 시정수 약 2분

self.slow += (med - self.slow) * self.EMA_ALPHA
drift = med - self.slow
if drift > 0.004 or med >= 4.15:   # 기준선보다 빠르게 오름 = 전류 유입
    self.charging = True
elif drift < -0.002:
    self.charging = False

if self.charging:
    s = 100.0 if med > 4.13 else volt_to_soc(med - CHG_OFFSET)
else:
    s = volt_to_soc(med)
```

`med >= 4.15` 절대조건이 왜 필요한가: **완충되면 충전기가 CV 단계로 들어가 전압을 4.2V로 고정**합니다. 더 이상 안 오르니 추세 판정만으로는 충전을 못 봅니다. 부하를 받으면서 4.15V 이상을 유지하는 건 외부 전원이 붙어 있을 때뿐이므로 절대값으로 잡습니다.

> 정확한 잔량이 꼭 필요하면 정공법은 쿨롱 카운터(INA219 등 전류 적산)입니다. 이 방식은 어디까지나 추정입니다.

### 9-4. 상시 비전 파이프라인 제거 — 최대 절감 항목

`top`으로 재보면 아무것도 안 하는 대기 상태에서 이렇게 먹고 있었습니다.

```
카메라 데몬 (1280x960 @5fps)   10.0%
coral_vision (5fps 추론 루프)   6.0%
chatbot-ui                      2.0%
```

CPU 18%를 상시 태우는 것도 문제지만, 더 큰 건 **카메라 센서와 Coral USB가 계속 전원을 먹는다**는 점입니다. 질문할 때만 찍으면 되는 기능입니다.

`coral_vision.py`를 **온디맨드**로 재작성합니다.

- 5fps 루프 삭제, `start_stream` 요청 안 함
- `/latest` 요청이 올 때 데몬에 `{"cmd":"capture"}`로 **그 순간** 한 장 찍음
- 2초 캐시(`CACHE_SEC`), `?force`로 우회

측정 결과 응답은 오히려 빨라졌습니다.

```
{"objects":[{"label":"tv","score":0.72}],"capture_ms":18.1,"prep_ms":13.8,"infer_ms":30.1}
real 0m0.084s
```

> **⚠️ 교체 후 반드시 확인**: 서비스만 바꾸면 예전 서비스가 보낸 `start_stream` **참조가 데몬에 남아** 계속 촬영합니다. 실제로 교체 후에도 `web_live.jpg`가 갱신되고 CPU가 9%였습니다. `stop_stream`을 참조 수만큼 보내거나, 간단히 `sudo systemctl restart chatbot`으로 데몬을 새로 띄우세요.

```bash
# 스트리밍이 멈췄는지 = 두 시각이 같아야 정상
ls -l --time-style=+%H:%M:%S ~/whisplay-ai-chatbot/data/camera_feed/web_live.jpg
sleep 10
ls -l --time-style=+%H:%M:%S ~/whisplay-ai-chatbot/data/camera_feed/web_live.jpg
```

### 9-5. LCD 백라이트 자동 디밍

대기 상태에서 남은 최대 소비 항목입니다. 기능은 이미 있는데 앱이 막고 있습니다 — `dist/device/display.js`가 화면 갱신마다 `changedValuesObj.brightness = 100`으로 **100%를 강제**합니다.

패치는 JS가 아니라 **파이썬 쪽에** 넣는 게 안전합니다. JS의 상태 diff 로직을 건드리지 않아도 되고, 최종 결정권이 `chatbot-ui.py`에 있기 때문입니다.

```python
class _BacklightMgr(object):
    # 이 키들만 들어온 갱신은 "활동"으로 세지 않는다
    PASSIVE_KEYS = set([
        "battery_level", "battery_color", "wifi_signal_level", "vpn_connected",
        "network_connected", "brightness", "transaction_id", "response",
        "music_progress", "music_duration_ms",
    ])
```

**`PASSIVE_KEYS`가 핵심입니다.** 배터리 잔량·와이파이 아이콘은 주기적으로 갱신되는데, 이걸 활동으로 세면 타이머가 계속 리셋되어 화면이 영원히 안 어두워집니다.

소켓 핸들러의 기존 코드를 이렇게 바꿉니다.

```python
# 변경 전
if brightness:
    whisplay.set_backlight(brightness)

# 변경 후
BACKLIGHT.on_message(content)
if brightness:
    BACKLIGHT.on_brightness_request(brightness)
```

`.env` 설정:

```bash
LCD_BRIGHTNESS=60          # 활성
LCD_IDLE_BRIGHTNESS=5      # 대기 (0은 쓰지 마세요, 아래 주의 참고)
LCD_IDLE_SEC=60
```

> **주의**: `chatbot-ui.py`의 원래 코드가 `if brightness:`라 **0은 falsy로 취급**되어 완전 소등이 안 됩니다. 5%면 "켜져 있다"는 건 보이면서 전력은 거의 안 씁니다. 굳이 끄려면 그 조건을 `if brightness is not None:`으로 함께 고쳐야 합니다.

버튼을 누르면 상태가 바뀌며 화면 갱신이 오므로 **자동으로 복귀**합니다. 별도 웨이크 처리가 필요 없습니다.

### 9-6. ollama 조건부 기동 — 클라우드 모드에서 RAM 1.8GB 회수

기존 `whisplay-mode.sh`는 `.env` 복사와 chatbot 재시작만 하고 **ollama 수명주기를 관리하지 않았습니다.** 그래서 클라우드 모드에서도 로컬 LLM이 1.8GB를 물고 상주했습니다.

공통 적용 스크립트 `/usr/local/bin/whisplay-apply-mode.sh`로 분리하고, 자동 감시기와 수동 전환기가 둘 다 이걸 호출하게 합니다.

**오프라인 전환 시 — 순서가 중요합니다.**

```bash
systemctl start ollama
# /api/tags 로 데몬 기동 확인 (최대 60초)
# → .env 교체 → chatbot 재시작
```

ollama가 준비되기 전에 chatbot이 올라오면 첫 질문이 연결 실패로 끝납니다.

**그런데 `/api/tags`는 데몬만 확인합니다.** 모델 가중치는 아직 RAM에 없어서 첫 질문에서 10~20초를 더 기다립니다. chatbot이 재시작하는 동안 백그라운드로 미리 적재하면 이 지연이 사라집니다.

```bash
MODEL="$(sed -n 's/^OLLAMA_MODEL=//p' "$SRC" | tr -d "\"'" | head -1)"
( curl -s --max-time 180 http://127.0.0.1:11434/api/generate \
    -H 'Content-Type: application/json' \
    -d "{\"model\":\"$MODEL\",\"prompt\":\"hi\",\"stream\":false,\"options\":{\"num_predict\":1}}" \
    -o /dev/null ) &
```

여기에 ollama 기본값 문제가 하나 더 있습니다. `keep_alive` 기본이 **5분**이라 잠깐 안 쓰면 모델이 내려가고 다음 질문이 다시 느려집니다. 어차피 오프라인 모드에서만 뜨므로 상주시킵니다.

```bash
sudo mkdir -p /etc/systemd/system/ollama.service.d
printf '[Service]\nEnvironment=OLLAMA_KEEP_ALIVE=-1\n' | sudo tee /etc/systemd/system/ollama.service.d/keepalive.conf
sudo systemctl daemon-reload
sudo systemctl disable ollama      # 부팅 자동 기동 해제
```

**클라우드 복귀 시**는 반대 순서 — `.env` 교체 → chatbot 재시작 → `systemctl stop ollama`.

**자가 치유가 필요한 이유**: `ollama`를 disable 하면 "인터넷 없는 곳에서 부팅 → 오프라인 모드인데 LLM이 없음"이 생깁니다. 감시 루프에 이 조건을 넣습니다.

```bash
need_apply=0
[ "$want" != "$now" ] && need_apply=1
# 오프라인인데 ollama가 죽어 있으면 (부팅 직후 포함) 다시 세운다
if [ "$want" = offline ] && ! systemctl is-active --quiet ollama; then
  need_apply=1
fi
```

수동 전환기는 자동 감시기와 싸우지 않도록 **감시기를 멈추고 고정**하게 했습니다.

```bash
./switch-mode.sh offline   # 감시기 정지 + 오프라인 고정
./switch-mode.sh cloud     # 감시기 정지 + 클라우드 고정
./switch-mode.sh auto      # 자동 전환 재개
./switch-mode.sh           # 현재 모드/감시기 상태 확인
```

검증 로그:

```
[whisplay-mode] ollama 기동 중...
[whisplay-mode] ollama 준비 완료 (2초)
[whisplay-mode] 모델 사전 적재 시작: qwen3:1.7b
[whisplay-mode] offline 모드로 전환됨
[whisplay-mode] 모델 적재 완료: qwen3:1.7b      ← 5초

$ ollama ps
NAME          SIZE      PROCESSOR    UNTIL
qwen3:1.7b    1.9 GB    100% CPU     Forever
```

### 9-7. 효과가 없어서 하지 않은 것

**CPU 거버너 변경.** `powersave`로 바꾸려다 확인해 보니 Pi 5는 **최소 클럭이 이미 1.5GHz**(최대 2.4GHz)입니다. 아이들에서 이미 바닥이라 대기 소비는 그대로고, 대화 처리 중 순간 부스트만 막는 정도입니다.

```bash
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor   # ondemand
vcgencmd measure_clock arm                                   # 1500012800
```

다른 SBC 가이드를 그대로 따라 하지 말고 **자기 보드의 실제 클럭 범위를 먼저 확인**하세요.

### 9-8. 정리

| 항목 | 조치 | 효과 |
|---|---|---|
| 상시 비전 파이프라인 | 카메라 스트리밍 중단 + Coral 온디맨드 | CPU 상시 16% 제거, 센서·TPU 상시 전력 제거 |
| LCD 백라이트 | 60% + 60초 후 5% 자동 디밍 | 대기 중 최대 항목 절감 |
| ollama 상주 | 클라우드 모드에서 미기동 | RAM 1.8GB + 상시 전력 회수 |
| Bluetooth | `systemctl disable --now bluetooth` | 소폭 |
| 잔량 게이지 | 전압 기반 + 충전 감지로 교체 | (절전 아님) 측정 신뢰도 확보 |
| CPU 거버너 | 변경 안 함 | Pi 5는 아이들이 이미 최소 클럭 |

효과 검증은 `battery_log.csv`의 **전압 기울기**로 하세요. 표시 %가 아니라 전압입니다.

```bash
sudo systemctl enable --now battery-log
# 어댑터 빼고 방치 (질문하지 말 것 - 대기 소모를 재는 것이므로)
awk -F, 'NR%10==0 {print $1"  "$2"V  "$3"%"}' /home/pi/battery_log.csv
```

### 9-9. 실측 방전 곡선

18650 2000mAh 2병렬(약 14.8Wh), 클라우드 모드, 대기 상태(질문 없음) 기준입니다.

```
16:42  4.000V  92%   ← 어댑터 분리 직후 (부하 걸리며 4.219 → 4.000 으로 처짐)
17:13  3.877V  72%
17:44  3.779V  59%
18:14  3.664V  43%
18:33  3.580V  27%   ← 1시간 51분 경과
```

| 지표 | 값 |
|---|---|
| 대기 소모율 | 분당 0.59% |
| 총 대기 사용시간 | 약 2시간 50분 (컷오프 여유 포함 2시간 40분) |
| 평균 소비전력 | 약 5.2W (14.8Wh ÷ 2.83h) |

Pi 5가 아이들에서 4~5W를 쓰는 것을 감안하면 정직한 수치입니다. 최초 관측이었던 "20분에 70%"는 게이지 오류였습니다.

> **⚠️ 비교 측정의 함정**: 최적화 전후를 비교하려면 **같은 전압 구간**을 통과하는 시간을 재야 합니다. 리튬이온은 전압대마다 dV/dQ가 크게 달라서, 3.9V 구간의 V/분과 3.5V 구간의 V/분은 같은 전력이어도 값이 다릅니다. 그리고 로그에 여러 충·방전 사이클이 섞여 있으면 `awk`의 첫 통과 검출이 엉뚱한 사이클을 잡습니다. 타임스탬프로 구간을 먼저 자르세요.

> 더 확실한 지표는 **어댑터 분리부터 종료까지의 총 시간**입니다. 전압 구간 계산이 필요 없고 "완충 후 몇 시간 쓸 수 있나"라는 실사용 질문에 바로 답이 됩니다.

---

## 10단계. 웹 검색 붙이기

챗봇에 **이미 구현돼 있습니다.** 새로 만들 필요가 없고, 구조만 알면 설정 몇 줄로 끝납니다.

### 10-1. 검색 도구는 세 개, 층이 다릅니다

`dist/config/web-search.js`를 보면 등록 조건이 두 단계로 나뉩니다.

```js
const webSearchEnabled = process.env.WEB_SEARCH_ENABLED !== "false";   // 기본 true
const legacyWebSearchEnabled =
      process.env.WEB_SEARCH_LEGACY_ENABLED === "true" ||
      isConfiguredValue(tavilyApiKey) || isConfiguredValue(serpApiKey) || ...
```

| 도구 | 검색 엔진 | 등록 조건 | 용도 |
|---|---|---|---|
| `fetch_webpage` | (직접 HTML) | 기본 활성 | 사용자가 URL을 지정했을 때만 |
| `web_search` | **DuckDuckGo** | 기본 활성 | 폴백 — 키가 필요 없음 |
| `webSearch` | Tavily / SerpAPI / Bing / Google | **키가 있을 때만** | 기본 검색 — 결과가 정제돼 있음 |

> **키 없이도 이미 검색이 됩니다.** `web_search`가 DuckDuckGo를 쓰기 때문입니다. 로그에서 `[WebSearch] DuckDuckGo returned 5 result(s)`로 확인됩니다. 다만 비공식 경로라 언제 막힐지 모르고, 결과가 LLM용으로 정제돼 있지 않습니다.

### 10-2. Tavily 키 등록

무료 1,000회/월, 카드 등록 불필요입니다. https://tavily.com 에서 발급받아 `tvly-`로 시작하는 키를 넣습니다.

```bash
# env.cloud 에 추가 (env.offline 에는 넣지 않습니다 - 인터넷이 없는 모드입니다)
TAVILY_API_KEY=tvly-...
WEB_SEARCH_PROVIDER=tavily
WEB_SEARCH_MAX_RESULTS=3
```

`WEB_SEARCH_MAX_RESULTS`는 기본 5인데 **3으로 줄이는 것을 권합니다.** 음성으로 읽어주는 기기라 5건이면 답변이 지나치게 길어집니다.

적용 후 로그에서 확인합니다.

```
[WebSearch] Enabled with provider: tavily
[WebSearch] Adding 3 search tool(s): fetch_webpage, web_search, webSearch
```

> `[WebSearch] Adding 2 search tool(s)` 로 나오면 키가 거부된 것입니다. `isConfiguredValue()`가 빈 값·placeholder를 걸러내므로 `.env`에 따옴표나 공백이 섞이지 않았는지 확인하세요.

### 10-3. ⚠️ 도구가 셋이면 모델은 엉뚱한 걸 고릅니다

키를 넣어도 끝이 아닙니다. 실제로 "오늘 의정부 날씨"를 물었더니 모델이 `fetch_webpage`를 골랐습니다.

```
tool: 'fetch_webpage'
resultPreview: '...Advertisement 현재 -- -- -- 체감 온도 -- H ...'
```

응답: *"The Weather Channel에 따르면 현재 의정부시의 날씨 정보는 '--'로 표시되어..."*

**날씨 사이트는 숫자를 자바스크립트로 그립니다.** HTML만 긁는 `fetch_webpage`로는 값이 빈 채로 옵니다. 모델은 그 `--`를 그대로 읽어줬습니다.

시스템 프롬프트로 우선순위를 못박으면 해결됩니다. `SYSTEM_PROMPT` 끝에 덧붙입니다.

```
날씨, 뉴스, 환율, 스포츠 결과처럼 최신 정보가 필요한 질문에는
반드시 webSearch 도구를 먼저 사용하세요.
webSearch 가 실패하거나 결과가 부실하면 web_search 도구로 다시 시도하세요.
fetch_webpage 는 사용자가 특정 URL 을 직접 알려준 경우에만 사용하세요.
날씨 사이트는 숫자를 자바스크립트로 표시하기 때문에
fetch_webpage 로 읽으면 값이 비어 있습니다.
검색 결과의 온도가 화씨(F) 로 되어 있으면 반드시 섭씨(C) 로 환산해서 답하세요.
검색 결과에 값이 없으면 그대로 읽지 말고 다른 검색어로 다시 시도하세요.
```

**화씨 환산이 왜 필요한가**: Tavily가 영어권 소스를 물어오면 `expect a temperature of 81°F` 같은 요약이 옵니다. 그대로 읽으면 "화씨 81도"라고 말하는 기기가 됩니다.

적용 후 결과:

```
tool: 'webSearch'
'Summary: Today in Uijeongbu, expect a temperature of 81°F with no precipitation.
 Winds will come from the southeast at 3 m/s. Humidity is high at 85%.'

→ "오늘 의정부 날씨는 섭씨 27도이며 비 소식은 없고 남동풍이 초속 3m로
   불겠습니다. 습도는 85%로 다소 높을 예정입니다."
```

### 10-4. 무료 한도를 넘기면

Tavily 1,000회를 다 써도 `web_search`(DuckDuckGo)가 남아 있어 검색이 완전히 죽지는 않습니다. 프롬프트에 폴백 지시를 넣어둔 이유입니다.

---

## 11단계. 사용성 다듬기

### 11-1. 원인 불명 버그는 진입점을 닫는 것도 방법입니다

더블클릭으로 들어가는 카메라 모드에서 화면이 검게 죽는 버그가 있었습니다. `camera_mode = true`가 되면 `render_frame`이 `return False`로 빠지는데, 카메라 스레드와 렌더 스레드의 경합으로 보이지만 재현 조건을 특정하지 못했습니다.

그런데 **이 기능은 잉여였습니다.** 사진은 `showCapturedImage` 도구가 카메라 데몬에 `capture` 명령을 보내 찍고, 이 경로는 `camera_mode`와 무관합니다. 즉 더블클릭을 막아도 잃는 게 없습니다.

`dist/core/chat-flow/states.js`에서 콜백 등록에 조건을 겁니다.

```js
// 변경 전
if (ctx.enableCamera) {

// 변경 후
if (ctx.enableCamera && process.env.DISABLE_CAMERA_MODE !== "true") {
```

안내 문구도 같은 조건으로 감쌉니다. 안 되는 조작을 안내하면 안 되니까요.

```js
`버튼을 길게 눌러 말하세요${(ctx.enableCamera && process.env.DISABLE_CAMERA_MODE !== "true") ? ",\ndouble click to launch camera" : ""}.`
```

```bash
# .env
DISABLE_CAMERA_MODE=true
```

> **⚠️ `ENABLE_CAMERA=false`로 끄면 안 됩니다.** 그러면 챗봇이 카메라 데몬 자체를 안 띄우고, 우리가 쓰는 `showCapturedImage` → 데몬 `capture` 경로가 같이 죽습니다. 더블클릭 콜백만 정확히 막아야 합니다.

`.env` 스위치로 만들어두면 나중에 근본 원인을 찾았을 때 한 줄로 되돌릴 수 있습니다.

### 11-2. 화면 안내 문구 한글화

기본 문구가 영어입니다. `states.js`의 idle 상태에서 한 줄만 바꾸면 됩니다.

```js
`Long Press the button to say something${...}.`   // 변경 전
`버튼을 길게 눌러 말하세요${...}.`                  // 변경 후
```

단, 화면 좌측 상단의 `idle` / `answering` 같은 **상태 표시는 건드리지 마세요.** 이 문자열들은 상태 전이 로직에서 비교에 쓰입니다.

`dist`와 `src` 양쪽에 같은 패치를 넣어두면 나중에 `npm run build`를 해도 유지됩니다.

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
| 잔량 %가 전압과 따로 논다 | MAX17040 SOC 레지스터 미보정 | 전압 기반 게이지로 교체 (9-1, 9-2) |
| 충전 중 잔량이 100%로 튐 | 충전기가 단자전압을 먼저 올림 | 추세+절대값으로 충전 감지 후 0.12V 보정 (9-3) |
| 비전 서비스를 껐는데 CPU가 그대로 | 데몬에 `start_stream` 참조가 남음 | `sudo systemctl restart chatbot` 으로 데몬 재기동 (9-4) |
| 화면이 절대 안 어두워짐 | 배터리·와이파이 갱신을 활동으로 셈 | `PASSIVE_KEYS` 로 주기적 갱신 제외 (9-5) |
| 오프라인 첫 질문이 10~20초 | 데몬만 떴고 모델은 미적재 | 전환 시 백그라운드 워밍업 + `OLLAMA_KEEP_ALIVE=-1` (9-6) |
| 인터넷 없는 곳에서 부팅하면 LLM 없음 | ollama disable + 모드 상태가 이미 offline | 감시 루프에 자가 치유 조건 추가 (9-6) |
| 검색을 안 하고 "웹사이트에서 확인하세요" | 검색 도구 미등록 | chatbot.log 에서 `Adding N search tool(s)` 확인 (10-2) |
| 날씨를 물으면 값이 `--` 로 나옴 | 모델이 fetch_webpage 를 고름 | 시스템 프롬프트로 webSearch 우선 지시 (10-3) |
| 기온을 화씨로 말함 | 영어권 검색 소스 | 프롬프트에 섭씨 환산 지시 추가 (10-3) |
| chatbot 로그가 journalctl 에 없음 | 파일로 출력됨 | `tail -f ~/whisplay-ai-chatbot/chatbot.log` (5-10) |
| 기억 제목이 "빈 문자열" 로 저장됨 | 프롬프트가 그 단어를 출력하게 유도 | 조건부 침묵 지시를 없애고 명사구 제목을 강제 (8-3-2) |
| 기억 제목이 "~없습니다" 문장으로 나옴 | 사실 유무를 판정시키는 프롬프트 구조 | 판정 틀 제거 + 예시로 형식 고정 (8-3-2) |
| 저장된 내용을 물으면 모른다고 함 | 모델이 searchLocalMemory 를 호출 안 함 | 프롬프트에 "모른다고 답하기 전에 검색하라" 명시 (8-3-3) |
| 프리픽스로 한국어를 시켰는데 중국어가 나옴 | 코드에 중국어 기본 프롬프트가 하드코딩 | local-memory.js 의 프롬프트·서식 교체 (8-3-4) |
| 공용 기기인데 남의 정보로 답함 | 메모리에 사용자 구분이 없음 | 프로필에 공용 기기임을 명시하고 되묻게 함 (8-3-5) |
| 더블클릭 후 화면이 검게 죽음 | 원인 미상 (스레드 경합 추정) | DISABLE_CAMERA_MODE=true 로 진입점 차단 (11-1) |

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
