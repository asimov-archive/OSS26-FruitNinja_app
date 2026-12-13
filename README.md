# OSS26-FruitNinja_app

## 1. What it does

FingerSlash는 손끝으로 과일을 베는 것을 목표로 하는 Pygame 게임입니다.
웹캠으로 검지 끝을 찾아([FingerReader](https://github.com/asimov-archive/OSS26_FingerReader_lib)) 과일을 벱니다. 웹캠이 없으면 마우스로도 할 수 있습니다.

![시작 화면: START 버튼](docs/images/start.png)
![플레이 화면: 과일과 손끝 궤적](docs/images/playing.png)
![게임 오버 화면: 점수와 RESTART 버튼](docs/images/game-over.png)

## 2. Installation

Python 3.10~3.13이 필요합니다(3.14 이상은 Pygame 설치 파일이 아직 없음).
저장소를 `git clone`으로 받거나, Git 없이 **Code → Download ZIP**으로 받아 압축을 풀어도 됩니다.

```powershell
git clone https://github.com/asimov-archive/OSS26-FruitNinja_app
```

받은 폴더(`main.py`가 있는 곳)에서 아래 스크립트를 실행하세요.

| OS | 설치 | 실행 |
| --- | --- | --- |
| Windows | `install.bat` 더블클릭 | `play.bat` 더블클릭 |
| macOS/Linux | `sh install.sh` | `sh play.sh` |

설치 스크립트는 `.venv` 가상환경을 만들고 `pip install -e .`로 게임을 설치합니다.
손 검출 라이브러리 FingerReader는 pip이 `pyproject.toml`에 고정된 커밋으로 함께 설치하므로 Git이 없어도 됩니다.
테스트 도구까지 설치하려면 `install.bat dev` 또는 `sh install.sh dev`를 사용합니다.
버전을 고르려면 `set PYTHON=C:\경로\python.exe` 후 `install.bat`, 또는 `PYTHON=/경로/python3 sh install.sh`를 실행합니다.

스크립트 대신 직접 설치할 수도 있습니다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
```

macOS/Linux에서는 `.\.venv\Scripts\python.exe` 대신 `.venv/bin/python`을 사용합니다.
게임만 실행할 경우에는 `-e .`로 설치할 수 있습니다.

## 3. Quick start

1. Windows는 `play.bat`을 더블클릭합니다. macOS/Linux는 `sh play.sh`를 실행합니다.
2. 게임 창의 시작 화면에서 고릅니다. 모든 버튼은 마우스로 클릭할 수 있습니다.
   - **손 / 마우스**: 입력 방식을 고릅니다.
   - **◀ N번 ▶**: 사용할 웹캠 번호를 고릅니다. 열리는 웹캠의 번호만 나옵니다(장치 이름은 표시되지 않습니다).
3. **START**를 클릭하거나, 검지 끝(마우스는 왼쪽 버튼을 누른 채)을 START 위에 1초 동안 머무르면 시작합니다.

손을 빠르게 휘둘러(마우스는 누른 채 끌어서) 과일을 벱니다. RESTART도 같은 방식이고, 창을 닫으면 종료됩니다.
고른 입력 방식과 웹캠 번호는 저장되어 다음 실행의 기본값이 됩니다.
웹캠을 열 수 없으면 시작 화면에 "웹캠을 열 수 없습니다"가 표시되고, 마우스로 플레이할 수 있습니다.

테스트·CI용 옵션: 뒤에 붙인 옵션은 그대로 전달됩니다(예: `sh play.sh --input mouse --max-frames 60`).
`--input`을 주면 입력 방식 선택을 건너뛰고, 지정한 입력 방식으로 START 화면이 열립니다. 저장된 입력 방식 대신 이 값을 씁니다.
`--input hand`는 저장된 웹캠 번호(시작 화면에서 마지막으로 고른 번호, 없으면 0번)를 그대로 엽니다.
`--input`으로 실행해도 저장된 설정은 바뀌지 않습니다.
`--max-frames N`은 N프레임 뒤 자동으로 끝내고, `--help`로 모든 옵션을 볼 수 있습니다.

웹캠 화면 가장자리(각 변의 15%)를 뺀 가운데 영역이 게임 화면 전체에 대응하므로, 손이 웹캠 화면 안에 있는 채로 네 모서리까지 닿습니다.
손이 잡히지 않으면 손 전체가 화면 안에 있는지, 조명이 충분한지 확인하세요.

최고 점수와 설정은 사용자 데이터 폴더(Windows `%LOCALAPPDATA%`, macOS `~/Library/Application Support`, Linux `~/.local/share`)의 `finger-slash-game/highscore.json`, `settings.json`에 저장되며, 환경 변수 `FINGER_SLASH_DATA_DIR`로 폴더를 바꿀 수 있습니다.
예전 버전이 실행 폴더에 남긴 기록은 처음 실행할 때 자동으로 옮겨집니다(원래 파일은 그대로 둡니다).

## 4. Dependencies

| 패키지 | 최소 버전 | 용도 | 라이선스 |
| --- | --- | --- | --- |
| Pygame | 2.5 | 창, 그래픽, 마우스 입력 | LGPL 2.1 |
| NumPy | 1.24 | 좌표와 베기 판정 계산 | BSD 3-Clause |
| finger-slash-oss26 | 0.1.0 | 웹캠 프레임·손 랜드마크 검출 (MediaPipe·OpenCV 포함) | MIT, Apache-2.0 |
| pytest | 8 | 선택 설치 `[test]` | MIT |

finger-slash-oss26(FingerReader)는 PyPI에 아직 없어 GitHub ZIP 주소로 고정해 설치합니다.
고정된 버전은 `pyproject.toml`의 `dependencies`에 있는 `finger-slash-oss26` 한 줄이며, 버전을 바꿀 때는 이 파일의 이 한 줄만 고칩니다.

## 5. Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

화면 없이 실행을 확인하려면 PowerShell에서 다음 명령을 사용합니다.

```powershell
$env:SDL_VIDEODRIVER = "dummy"
$env:SDL_AUDIODRIVER = "dummy"
.\.venv\Scripts\python.exe main.py --input mouse --max-frames 60
Remove-Item Env:SDL_VIDEODRIVER, Env:SDL_AUDIODRIVER
```

### Windows 설치·웹캠 테스트 결과

- **직접 플레이:** 2026년 12월 12일에 앱 커밋 `83c4304`를 Windows와 Python 3.12.16의 기존 가상환경에서 실행했습니다. 노트북 내장 카메라로 손 입력을 사용해 과일 기본 점수 1점 증가, 폭탄에 따른 목숨 1개 감소, 점수 저장과 최고 점수 표시를 확인했습니다. 2026년 12월 13일에 같은 앱 커밋 `83c4304`로 진행한 후속 웹캠 플레이에서는 시작 → 플레이 → 게임 오버 → 재시작을 한 바퀴 확인했습니다.
- **새 환경 설치:** Windows에서 앱 커밋 `6665b98`의 GitHub ZIP을 풀고, FingerReader 고정 커밋 `4255929`의 별도 ZIP 내용을 `libs/FingerReader`에 배치했습니다. Python 3.12.16으로 새 가상환경을 만든 뒤 `python -m pip install -e libs/FingerReader -e ".[test]"`를 실행해 설치했습니다([#80](https://github.com/asimov-archive/OSS26-FruitNinja_app/pull/80) 이전 절차). 현재는 `python -m pip install -e ".[test]"`로 앱과 FingerReader를 함께 설치합니다. 당시 이 PC에서는 Windows 앱 제어 정책이 MediaPipe DLL을 차단해 손 입력 실행이 실패했습니다(`WinError 4551`). 같은 환경에서 `python main.py --input mouse`는 정상 실행됐습니다.

## 6. Documentation

- [팀 규칙](docs/team-rules.md)

## 7. Release

현재 버전은 1.0.0입니다(`pyproject.toml`).
게임은 PyPI에 배포하지 않습니다. 2절처럼 저장소 소스를 받아 `install.sh` 또는 `install.bat`으로 설치합니다.
손 검출 라이브러리 FingerReader(`finger-slash-oss26`)는 이때 GitHub에서 함께 설치됩니다.
PyPI는 직접 URL 의존성(`이름 @ URL`)이 있는 패키지를 받지 않으므로, 라이브러리가 PyPI에 올라가기 전에는 게임도 PyPI에 올릴 수 없습니다.

## 8. Team

| 이름 | GitHub |
| --- | --- |
| 양희 | Cat0412 |
| 김민찬 | QuivyGM |
| 하나근 | nageun-ha |
| 유재준 | yj2trigger |
| 이지민 | leejimin1016 |

AI를 사용한 변경은 PR에 도구, 사용 위치와 방식, 작성자가 직접 수정하거나 확인한 내용을 공개합니다.
자세한 협업 방식은 [팀 규칙](docs/team-rules.md)을 참고하세요.

## 9. License

[MIT License](LICENSE).
