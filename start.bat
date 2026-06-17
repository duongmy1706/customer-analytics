@echo off
chcp 65001 >nul
title AI Customer Analytics Platform

echo.
echo ╔══════════════════════════════════════════════════════════╗
echo ║     AI-Powered Customer Analytics Platform              ║
echo ║     FastAPI + XGBoost + OpenAI GPT-4o-mini              ║
echo ╚══════════════════════════════════════════════════════════╝
echo.

python --version >nul 2>&1
if errorlevel 1 (echo [ERROR] Python chua duoc cai. Tai tai https://python.org & pause & exit /b 1)
echo [OK] Python found.

if not exist "venv\" (
    echo [INFO] Tao virtual environment...
    python -m venv venv
)
call venv\Scripts\activate.bat

echo [INFO] Kiem tra thu vien...
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo [INFO] Cai thu vien (lan dau, ~2 phut)...
    pip install -r requirements.txt -q
    if errorlevel 1 (echo [ERROR] Cai dat that bai! & pause & exit /b 1)
)
pip show xgboost >nul 2>&1
if errorlevel 1 (
    echo [INFO] Cai xgboost...
    pip install xgboost>=2.0.0 -q
)
pip show openai >nul 2>&1
if errorlevel 1 (
    echo [INFO] Cai openai...
    pip install openai -q
)
echo [OK] Thu vien san sang.

echo [INFO] Mo frontend...
start "" "frontend\index.html"

echo.
echo [SERVER] Khoi dong tai http://localhost:8000
echo [SERVER] API Docs: http://localhost:8000/docs
echo [SERVER] OpenAI GPT-4o-mini da duoc cau hinh san
echo [SERVER] Nhan Ctrl+C de dung
echo.

cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
pause
