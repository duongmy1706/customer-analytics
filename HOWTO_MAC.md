# Hướng dẫn chạy trên Mac

## Cách 1 — Dùng script (đơn giản nhất)

```bash
# Mở Terminal, cd vào thư mục project
cd ~/Downloads/customer-analytics-main

# Cấp quyền và chạy
chmod +x start.sh
./start.sh
```

---

## Cách 2 — Thủ công từng bước

```bash
# Bước 1: cd vào thư mục project
cd ~/Downloads/customer-analytics-main

# Bước 2: Tạo và kích hoạt virtual environment
python3 -m venv venv
source venv/bin/activate

# Bước 3: Cài thư viện
pip install -r requirements.txt

# Bước 4: Chạy server
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Bước 5: Mở frontend (tab Terminal mới hoặc mở thủ công)
open ../frontend/index.html
```

---

## Cấu hình AI Chatbot (tuỳ chọn)

Dashboard chạy đầy đủ mà **không cần** OpenAI key hay olist.db.

Để dùng AI Chatbot với SQL query live:
1. Vào tab **AI Chatbot** → click ⚙️ → nhập OpenAI API key → **Lưu & Test**
2. Đặt file `olist.db` vào thư mục `data/` (xem README để biết cách tạo)

---

## Lỗi thường gặp trên Mac

| Lỗi | Nguyên nhân | Fix |
|-----|-------------|-----|
| `command not found: venv\Scripts\activate` | Dùng lệnh Windows trên Mac | Dùng `source venv/bin/activate` |
| `Could not import module "main"` | Chạy uvicorn sai thư mục | `cd backend` trước khi chạy uvicorn |
| `ModuleNotFoundError: xgboost` | Chưa cài xgboost | `pip install xgboost>=2.0.0` |
| `Address already in use` | Port 8000 đã bị dùng | `lsof -ti:8000 \| xargs kill` |

---

## Cấu trúc thư mục

```
customer-analytics-main/     ← mở Terminal ở đây
├── backend/
│   └── main.py              ← uvicorn chạy từ đây
├── frontend/
│   └── index.html           ← mở file này vào Chrome
├── data/                    ← JSON + .pkl models (+ olist.db nếu có)
├── venv/                    ← tự tạo khi chạy script
├── requirements.txt
├── start.sh                 ← Mac/Linux launcher
└── start.bat                ← Windows launcher
```
