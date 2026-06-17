#!/bin/bash
set -e

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║     AI Customer Analytics Platform                  ║"
echo "║     FastAPI + OpenAI GPT-4o-mini                    ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""

# Check Python
if ! command -v python3 &>/dev/null; then
  echo "[ERROR] Python3 chưa cài. Chạy: brew install python3"
  exit 1
fi
echo "[OK] $(python3 --version)"

# Go to project root (wherever start.sh is)
cd "$(dirname "$0")"
echo "[INFO] Project dir: $(pwd)"

# Create venv
if [ ! -d "venv" ]; then
  echo "[INFO] Tạo virtual environment..."
  python3 -m venv venv
fi

# Activate venv
source venv/bin/activate
echo "[OK] Virtual env activated"

# Install dependencies
echo "[INFO] Kiểm tra thư viện..."
pip install -r requirements.txt -q
echo "[OK] Thư viện sẵn sàng"

# Open frontend in browser
echo "[INFO] Mở frontend..."
open frontend/index.html 2>/dev/null || echo "[INFO] Mở thủ công: frontend/index.html"

# Run server
echo ""
echo "[SERVER] http://localhost:8000"
echo "[SERVER] API Docs: http://localhost:8000/docs"
echo "[SERVER] Ctrl+C để dừng"
echo ""

cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
