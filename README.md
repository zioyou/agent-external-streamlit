# 🚀 Zio Agent Protocol Tester UI

Zio Agent Protocol 표준 스펙(v0.1.6)을 완벽하게 테스트하고 검증하기 위해 구성된 **독립적인 웹 애플리케이션(Streamlit 기반)**입니다.

오케스트레이터(외부 시스템)가 Zio의 API를 어떻게 호출하고 데이터를 관리(상태 저장)하는지를 한 눈에 파악할 수 있도록 만들어졌습니다.

## 🛠️ 기능 특징

- 🤖 **에이전트 검색, 조회 스키마 확인 (`/agents`)**
- 🧵 **멀티턴 대화를 위한 쓰레드(Thread) 세션 발급 및 관리 (`/threads`)**
- ⚡ **비동기/동기 워커 호출 방식 시뮬레이터, 실시간 채널 답변 렌더링 (`/runs`)**
- 💾 **(예정) 저장된 전역 상태(KV 메타데이터) 보기 기능 (`/store`)**

<br/>

## 📝 실행 전 필수 조건

1. Zio 서버가 실행되어 있어야 합니다. (기본 `http://localhost:8000`)
2. `core/imsi1.json` 또는 웹 UI를 통해 저장된 에이전트의 모델이 `lmstudio`의 로컬 모델 등 정상 동작 가능 상태로 "Workflow 컴파일"이 1회 이상 완료되어 있어야 합니다.

<br/>

## 📥 설치 및 실행 방법

아래 명령어들을 순서대로 터미널에 복사/붙여넣기 하세요.

### 1단계: 가상 환경(venv) 구성 및 패키지 설치

이 명령어는 `venv`라는 폴더를 만들어서 기존 시스템 환경과 충돌 없이 안전하게 Streamlit 패키지를 설치하게 해줍니다.

```bash
cd ~/agent.zio/samples/agent_tester
./run.sh
```

### 2단계: 앱(UI) 실행

설치가 정상적으로 완료된 후, 브라우저를 띄워 UI로 접속하기 위한 러닝 명령어입니다.

```bash
cd ~/agent.zio/samples/agent_tester
source venv/bin/activate
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

> **성공적으로 실행되면** `http://localhost:8501` 이라는 주소가 나타나고, 브라우저에서 멋진 UI 애플리케이션을 확인하실 수 있습니다!

<br/>

## ⚠️ 문제 해결 (Troubleshooting)

- **`Agent ID must be numeric` 혹은 `Agent를 찾을 수 없음` 오류가 난다면:**
  Zio 서버의 `api` 컨테이너를 재시작해보세요. 최신 코드(문자형 ID 지원) 반영이 지연되었을 수 있습니다. (`docker compose restart api`)
- **`Timeout` 이 계속 뜨거나 로딩이 빙글빙글 돈다면:**
  에이전트 컴파일을 다시 한 번 돌려주시거나, LM Studio 쪽 API 서버가 실행되었는지, 로컬 도커 네트워크 망에서 `http://host.docker.internal:1234` 통신이 허용되어 있는지 확인해주세요.
