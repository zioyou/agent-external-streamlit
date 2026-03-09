#!/bin/bash
# Zio Agent Protocol Tester 실행 스크립트

echo "=============================================="
echo "🚀 Zio Agent Protocol UI Tester Setup"
echo "=============================================="

cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
    echo "가상환경(venv)을 생성합니다..."
    python3 -m venv venv
fi

echo "패키지를 설치합니다..."
source venv/bin/activate
pip install -r requirements.txt > /dev/null

echo "=============================================="
echo "✅ 준비 완료!"
echo "아래 명령어를 복사하여 터미널에서 실행해주세요:"
echo ""
echo "cd ~/agent.zio/samples/agent_tester && source venv/bin/activate && streamlit run app.py --server.port 8501 --server.address 0.0.0.0"
echo "=============================================="
