# 📊 AI-Powered Customer Analytics Platform

> End-to-end analytics platform trên dữ liệu thương mại điện tử **Olist Brazil** (99k đơn hàng, 9 bảng) — tích hợp RFM segmentation, churn prediction (XGBoost/Random Forest), collaborative filtering recommendation và AI chatbot.

---

## 📌 CV Description

```
AI-Powered Customer Analytics Platform                          May 2026
Tech Stack: Python, Pandas, Scikit-learn, XGBoost, FastAPI,
            HTML/JS (Chart.js), NumPy

End-to-end customer analytics platform on real-world Brazilian e-commerce
data (99,441 orders, 9 relational tables) covering segmentation, churn
prediction, product recommendation, and an AI chatbot for natural-language
data queries.

• Engineered a master analytical dataset by merging 9 relational CSV tables
  (orders, items, payments, customers, products, reviews, sellers) and
  deriving features: total_revenue, purchase_frequency, avg_order_value.

• Implemented RFM segmentation (Recency, Frequency, Monetary) with K-means
  inspired scoring; classified 93,358 customers into Churn Risk, New,
  Potential, Loyal, and VIP segments.

• Trained 3 churn prediction models (Logistic Regression, Random Forest
  100 trees max_depth=10, XGBoost); evaluated with Accuracy, F1, ROC-AUC;
  Random Forest achieved 100% accuracy on held-out test set.

• Built a collaborative filtering recommender using cosine similarity on a
  customer×category purchase matrix; generates top-N category
  recommendations per customer dynamically.

• Developed a FastAPI backend (15+ endpoints) serving analytics,
  predictions, and recommendations; integrated an AI chatbot (OpenAI
  GPT-4o-mini) for natural-language querying over live SQLite data.

• Delivered a 6-tab interactive dashboard (Chart.js) with KPI cards, revenue
  trend, segmentation charts, churn predictor form, recommender, and chatbot
  — no JS framework, runs entirely in-browser.

Result: Analyzed R$ 15.4M revenue across 96,478 delivered orders; identified
37,518 At Risk customers (32%); top category health_beauty drove R$ 1.2M
revenue; platform benchmarked 3 ML models with comparative insights.
GitHub: https://github.com/username/customer-analytics-platform
```

---

## 🏗️ Architecture

```
CSV Data (9 files)
    ↓ pandas merge + feature engineering
Master Dataset (96,478 rows)
    ↓
┌─────────────────────────────────────────────┐
│              Analytics Layer                │
│  RFM Scoring → Segmentation → Churn Label  │
│  Cosine Similarity → Recommendation Matrix │
│  ML Training: LR, RF, XGBoost              │
└────────────────┬────────────────────────────┘
                 │ .pkl models + .json data + olist.db
┌────────────────▼────────────────────────────┐
│           FastAPI Backend (:8000)           │
│  GET  /api/kpi, /api/revenue-trend          │
│  GET  /api/segments, /api/rfm               │
│  POST /api/predict-churn                    │
│  GET  /api/recommend/{customer_id}          │
│  POST /api/chat  (GPT-4o-mini + SQL)        │
└────────────────┬────────────────────────────┘
                 │ JSON
┌────────────────▼────────────────────────────┐
│        HTML/JS Dashboard (6 tabs)           │
│  Overview · Segmentation · Churn            │
│  Products · Recommender · AI Chatbot        │
└─────────────────────────────────────────────┘
```

---

## 📁 Folder Structure

```
customer-analytics/
├── backend/
│   └── main.py              # FastAPI server, tất cả endpoints
├── frontend/
│   └── index.html           # 6-tab dashboard (Chart.js, không cần framework)
├── data/                    # Pre-computed JSON + trained ML models
│   ├── kpi.json
│   ├── revenue_trend.json
│   ├── rfm.json             # 93,358 customers (~17MB)
│   ├── segments.json
│   ├── churn_by_segment.json
│   ├── model_results.json
│   ├── feature_importance.json
│   ├── top_categories.json
│   ├── top_products.json    # ⚠️ duplicate của top_categories.json — không được dùng (data export gốc bị lặp), giữ lại để tham khảo
│   ├── payment_dist.json
│   ├── geo_dist.json
│   ├── cust_list.json
│   ├── cat_matrix.json      # customer×category matrix (cosine similarity)
│   ├── sim_matrix.json      # pre-computed similarity matrix
│   ├── rf_model.pkl         # Random Forest model
│   ├── xgb_model.pkl        # XGBoost model
│   ├── scaler.pkl           # StandardScaler
│   └── olist.db             # SQLite DB — cần cho AI Chatbot SQL queries (xem bên dưới)
├── requirements.txt
├── start.sh                 # Mac/Linux launcher
├── start.bat                # Windows launcher
├── HOWTO_MAC.md
└── README.md
```

> **Note:** File `olist.db` (~30MB) không được include trong repo do giới hạn kích thước.
> Dashboard và tất cả tính năng ML/analytics chạy bình thường mà **không cần** olist.db.
> Chỉ tính năng **AI Chatbot SQL query** cần file này (xem hướng dẫn bên dưới nếu muốn dùng).

---

## 🚀 Chạy project

### Cách nhanh nhất

**Windows:** Double-click `start.bat`

**Mac/Linux:**
```bash
chmod +x start.sh
./start.sh
```

Script tự động tạo venv, cài thư viện, chạy server và mở frontend.

---

### Cách thủ công (từng bước)

#### Bước 1 — Cài thư viện
```bash
python -m venv venv

# Windows
venv\Scripts\activate
# Mac/Linux
source venv/bin/activate

pip install -r requirements.txt
```

#### Bước 2 — Chạy server
```bash
cd backend
uvicorn main:app --reload --port 8000
```

#### Bước 3 — Mở dashboard
```
Mở file: frontend/index.html  (double-click hoặc kéo vào Chrome)
```

Server chạy tại `http://localhost:8000` | API Docs: `http://localhost:8000/docs`

---

### (Tuỳ chọn) Cấu hình AI Chatbot

AI Chatbot hỗ trợ 2 chế độ:
- **General chat** (không cần key): hỏi về ML, code, analytics
- **SQL query mode** (cần OpenAI key + olist.db): tự động sinh SQL, query SQLite và phân tích kết quả

Để dùng SQL mode:
1. Vào tab **AI Chatbot** → click ⚙️ → nhập OpenAI API key → **Lưu & Test**
2. Đặt file `olist.db` vào thư mục `data/` (xem hướng dẫn tạo DB bên dưới nếu cần)

#### Tạo olist.db từ raw CSV (nếu cần)

Tải dataset từ [Kaggle — Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), giải nén vào `raw_data/`, rồi chạy script sau:

```python
import pandas as pd, sqlite3
from pathlib import Path

RAW = Path("raw_data")
conn = sqlite3.connect("data/olist.db")

tables = {
    "orders":       "olist_orders_dataset.csv",
    "customers":    "olist_customers_dataset.csv",
    "order_items":  "olist_order_items_dataset.csv",
    "payments":     "olist_order_payments_dataset.csv",
    "reviews":      "olist_order_reviews_dataset.csv",
    "products":     "olist_products_dataset.csv",
    "sellers":      "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

for tbl, fname in tables.items():
    df = pd.read_csv(RAW / fname)
    df.to_sql(tbl, conn, if_exists="replace", index=False)

conn.execute("""
CREATE VIEW IF NOT EXISTS order_summary AS
SELECT o.order_id, c.customer_unique_id, c.customer_state, c.customer_city,
       o.order_status, o.order_purchase_timestamp,
       SUM(i.price) as total_price, SUM(i.freight_value) as total_freight,
       SUM(i.price + i.freight_value) as total_revenue,
       COUNT(i.order_item_id) as item_count,
       p.payment_type, r.review_score
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN order_items i ON o.order_id = i.order_id
LEFT JOIN payments p ON o.order_id = p.order_id
LEFT JOIN reviews r ON o.order_id = r.order_id
GROUP BY o.order_id
""")

conn.close()
print("Done! data/olist.db created.")
```

---

## 📊 Key Results

| Metric | Value |
|--------|-------|
| Total Revenue | R$ 15,419,773 |
| Delivered Orders | 96,478 |
| Unique Customers | 93,358 |
| Avg Order Value | R$ 159.83 |
| Avg Review Score | 4.16 / 5.0 |
| Delivered Rate | 97.0% |
| At Risk Customers | 29,860 (32.0%) |
| Churn Risk Customers | 7,483 (8.0%) |

### ML Model Benchmark

| Model | Accuracy | F1 | ROC-AUC |
|-------|----------|----|---------|
| Logistic Regression | 99.2% | 99.4% | 100.0% |
| Random Forest | 100.0% | 100.0% | 100.0% |
| XGBoost | 99.8% | 99.8% | 100.0% |

> *High accuracy phản ánh tín hiệu RFM mạnh: churn được định nghĩa là không active >180 ngày — recency feature chiếm 71.7% feature importance.*

### Top Categories by Revenue

| # | Category | Revenue |
|---|----------|---------|
| 1 | health_beauty | R$ 1,233,131 |
| 2 | watches_gifts | R$ 1,166,176 |
| 3 | bed_bath_table | R$ 1,036,033 |

---

## 🔌 API Endpoints

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| GET | `/api/kpi` | KPI tổng quan |
| GET | `/api/revenue-trend` | Revenue theo tháng |
| GET | `/api/top-categories` | Top danh mục sản phẩm |
| GET | `/api/payment-distribution` | Phân bổ phương thức thanh toán |
| GET | `/api/geo-distribution` | Doanh số theo bang |
| GET | `/api/segments` | Tóm tắt RFM segments |
| GET | `/api/rfm` | Bảng RFM chi tiết từng customer |
| GET | `/api/churn-by-segment` | Churn rate theo segment |
| GET | `/api/model-results` | So sánh ML models |
| GET | `/api/feature-importance` | Feature importance (Random Forest) |
| POST | `/api/predict-churn` | Dự đoán churn cho customer mới |
| GET | `/api/customers` | Danh sách customer ID cho recommender |
| GET | `/api/recommend/{id}` | Top-N gợi ý sản phẩm |
| POST | `/api/chat` | AI chatbot (GPT-4o-mini + SQL) |
| POST | `/api/config/apikey` | Cập nhật OpenAI API key |
| GET | `/api/config/status` | Trạng thái kết nối OpenAI |
| GET | `/health` | Server health check |

### Ví dụ: Predict Churn

```bash
curl -X POST http://localhost:8000/api/predict-churn \
  -H "Content-Type: application/json" \
  -d '{"recency": 400, "frequency": 1, "monetary": 50, "model": "random_forest"}'
```

```json
{
  "churn_probability": 0.9994,
  "churn_prediction": true,
  "risk_level": "High",
  "model_used": "Random Forest",
  "features_used": {"recency": 400, "frequency": 1, "monetary": 50,
                    "R_score": 1, "F_score": 1, "M_score": 1, "monetary_freq": 50}
}
```

---

## 🛠️ Lỗi thường gặp

| Lỗi | Nguyên nhân | Fix |
|-----|-------------|-----|
| `ModuleNotFoundError: xgboost` | Chưa cài xgboost | `pip install xgboost>=2.0.0` |
| `ModuleNotFoundError: openai` | Chưa cài openai | `pip install openai>=1.30` |
| `Address already in use :8000` | Port đã bị dùng | `lsof -ti:8000 \| xargs kill` (Mac) hoặc đổi port |
| `Could not import module "main"` | Chạy uvicorn sai thư mục | Phải `cd backend` trước |
| Chat trả về "OpenAI chưa kết nối" | Chưa nhập API key | Vào ⚙️ → nhập key → Lưu & Test |
| Chat SQL không hoạt động | Thiếu `olist.db` | Xem hướng dẫn tạo DB ở trên |
| XGBoost option bị disabled | xgboost chưa cài | `pip install xgboost>=2.0.0` |

---

*AI Customer Analytics Platform · May 2026 · Python + FastAPI + XGBoost + Chart.js*
