"""AI Customer Analytics Platform — FastAPI v3 (Fixed)
Fixes:
- OpenAI: real connection test on startup
- Chat: proper error messages per error type
- XGBoost: graceful fallback if not installed
"""
import os, json, pickle, sqlite3, re, traceback
from pathlib import Path
from typing import Optional, List
import numpy as np, pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass

try:
    from openai import OpenAI
    OPENAI_OK = True
except ImportError:
    OPENAI_OK = False
    print("[WARN] pip install openai>=1.30")

BASE  = Path(__file__).parent.parent
DATA  = BASE / "data"
FRONT = BASE / "frontend"
DB    = DATA / "olist.db"

def jl(n): return json.load(open(DATA / n, encoding="utf-8"))
kpi           = jl("kpi.json")
revenue_trend = jl("revenue_trend.json")
top_cats      = jl("top_categories.json")
payment_dist  = jl("payment_dist.json")
geo_dist      = jl("geo_dist.json")
segments      = jl("segments.json")
rfm_data      = jl("rfm.json")
churn_by_seg  = jl("churn_by_segment.json")
model_results = jl("model_results.json")
feat_imp      = jl("feature_importance.json")
cust_list     = jl("cust_list.json")

with open(DATA/"rf_model.pkl", "rb") as f: rf = pickle.load(f)

# XGBoost: graceful fallback
try:
    with open(DATA/"xgb_model.pkl", "rb") as f: xgb = pickle.load(f)
    XGB_OK = True
except Exception as e:
    xgb = None
    XGB_OK = False
    print(f"[WARN] XGBoost model not loaded: {e}")
    print("[WARN] pip install xgboost>=2.0.0")

with open(DATA/"scaler.pkl", "rb") as f: scl = pickle.load(f)
cat_matrix = pd.read_json(DATA/"cat_matrix.json")
sim_df     = pd.read_json(DATA/"sim_matrix.json")

# ── OpenAI state ────────────────────────────────────────────────────────────
DEFAULT_KEY = os.getenv("OPENAI_API_KEY", "")

OAI = {"connected": False, "error": "Not initialized", "client": None, "model": "gpt-4o-mini"}

def init_openai(key: str) -> dict:
    """Actually test the key against OpenAI API."""
    if not OPENAI_OK:
        OAI.update(connected=False, error="openai not installed — pip install openai>=1.30", client=None)
        return OAI
    if not key or len(key) < 20:
        OAI.update(connected=False, error="API key missing or too short", client=None)
        return OAI
    try:
        cli = OpenAI(api_key=key, timeout=15.0)
        cli.models.list()          # REAL test — throws if invalid
        OAI.update(connected=True, error=None, client=cli)
        print(f"[OpenAI] Connected OK")
    except Exception as e:
        err = str(e)
        if "401" in err or "authentication" in err.lower():
            msg = "API key không hợp lệ (401 Authentication Error)"
        elif "connection" in err.lower() or "timeout" in err.lower():
            msg = f"Không kết nối được OpenAI: {err}"
        else:
            msg = err
        OAI.update(connected=False, error=msg, client=None)
        print(f"[OpenAI] Failed: {msg}")
    return OAI

init_openai(DEFAULT_KEY)

# ── Prompts ──────────────────────────────────────────────────────────────────
SCHEMA = """SQLite — Olist Brazil E-Commerce (99k orders, 2016-2018):
orders(order_id,customer_id,order_status,order_purchase_timestamp,
       order_delivered_customer_date,order_estimated_delivery_date)
customers(customer_id,customer_unique_id,customer_city,customer_state)
order_items(order_id,order_item_id,product_id,seller_id,price,freight_value)
payments(order_id,payment_type,payment_installments,payment_value)
reviews(order_id,review_score,review_comment_message)
products(product_id,product_category_name)
sellers(seller_id,seller_city,seller_state)
category_translation(product_category_name,product_category_name_english)
VIEW order_summary(order_id,customer_unique_id,customer_state,customer_city,
                   order_status,order_purchase_timestamp,total_price,total_freight,
                   total_revenue,item_count,payment_type,review_score)
SQLite rules: dates 'YYYY-MM-DD HH:MM:SS' | strftime('%Y-%m',col) for month |
WHERE order_status='delivered' for clean data | LIMIT 50"""

CTX = f"""Pre-computed analytics:
Revenue: R${kpi['total_revenue']:,.0f} | Orders: {kpi['total_orders']:,} | Customers: {kpi['total_customers']:,}
AOV: R${kpi['avg_order_value']:.2f} | Review: {kpi['avg_review_score']}/5 | Delivered: {kpi['delivered_rate']}%
Segments: {' | '.join([f"{s['segment']}:{s['count']:,}" for s in segments])}
Churn(>180d inactive): AtRisk=100% | ChurnRisk=100% | Potential=65.9% | Loyal/New/VIP=0%
Top category: {top_cats[0]['category']} R${top_cats[0]['revenue']:,.0f}
Models: LR acc=99.2% | RF acc=100% | XGBoost acc=99.8%"""

SYS = f"""Bạn là AI Assistant thông minh trong nền tảng Customer Analytics (Olist Brazil e-commerce).

Bạn có HAI khả năng:
1. DATA ANALYTICS: Hỏi về data → viết SQL trong ```sql...``` → query SQLite thật → phân tích kết quả
2. GENERAL CHAT: Hỏi code, ML, kiến thức → trả lời như ChatGPT

DATABASE:
{SCHEMA}

CONTEXT:
{CTX}

QUY TẮC:
- Tiếng Việt (trừ khi user hỏi Anh)
- **bold** cho số liệu quan trọng  
- SQL phải SQLite-compatible
- Ngắn gọn, hữu ích, professional"""

# ── Schemas ──────────────────────────────────────────────────────────────────
class ChurnReq(BaseModel):
    recency: float; frequency: float; monetary: float; model: str = "random_forest"

class ChatReq(BaseModel):
    question: str; history: List[dict] = []

class KeyReq(BaseModel):
    api_key: str

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(title="AI Customer Analytics", version="3.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
if FRONT.exists():
    app.mount("/static", StaticFiles(directory=str(FRONT)), name="static")

@app.get("/", response_class=HTMLResponse)
async def root():
    idx = FRONT / "index.html"
    return HTMLResponse(idx.read_text("utf-8") if idx.exists() else "<a href='/docs'>Docs</a>")

@app.get("/health")
async def health():
    return {
        "status":           "ok",
        "openai_connected": OAI["connected"],
        "openai_error":     OAI["error"],
        "model":            OAI["model"],
        "xgboost_loaded":   XGB_OK,
        "db_exists":        DB.exists(),
        "db_size_mb":       round(DB.stat().st_size/1e6, 1) if DB.exists() else 0,
    }

@app.post("/api/config/apikey")
async def set_key(req: KeyReq):
    status = init_openai(req.api_key.strip())
    if status["connected"]:
        return {"status": "ok", "openai_connected": True, "model": "gpt-4o-mini"}
    raise HTTPException(400, detail=status["error"])

@app.get("/api/config/status")
async def cfg_status():
    return {k: v for k, v in OAI.items() if k != "client"}

@app.get("/api/kpi")
async def get_kpi(): return kpi
@app.get("/api/revenue-trend")
async def get_trend(): return revenue_trend
@app.get("/api/top-categories")
async def get_cats(limit: int = Query(10, ge=1, le=15)): return top_cats[:limit]
@app.get("/api/payment-distribution")
async def get_pay(): return payment_dist
@app.get("/api/geo-distribution")
async def get_geo(limit: int = Query(10, ge=1, le=27)): return geo_dist[:limit]
@app.get("/api/segments")
async def get_segs(): return segments
@app.get("/api/rfm")
async def get_rfm(segment: str = None, limit: int = Query(100, ge=1, le=500)):
    d = rfm_data
    if segment: d = [r for r in d if r.get("segment","").lower() == segment.lower()]
    return {"total": len(d), "data": d[:limit]}
@app.get("/api/churn-by-segment")
async def get_cbs(): return churn_by_seg
@app.get("/api/model-results")
async def get_mr(): return model_results
@app.get("/api/feature-importance")
async def get_fi(): return feat_imp

@app.post("/api/predict-churn")
async def predict(req: ChurnReq):
    # Derive RFM scores
    rs = max(1, min(5, 6 - int(req.recency / 60)))
    fs = max(1, min(5, int(req.frequency)))
    ms = max(1, min(5, int(req.monetary / 100)))
    monetary_freq = req.monetary * req.frequency   # 7th feature

    # 7 features: recency, frequency, monetary, R_score, F_score, M_score, monetary_freq
    X = np.array([[req.recency, req.frequency, req.monetary, rs, fs, ms, monetary_freq]])
    try:
        if req.model == "xgboost":
            if not XGB_OK:
                raise HTTPException(503, "XGBoost not installed. Run: pip install xgboost>=2.0.0")
            prob = float(xgb.predict_proba(X)[0][1]); mn = "XGBoost"
        else:
            prob = float(rf.predict_proba(X)[0][1]); mn = "Random Forest"
    except Exception as e:
        raise HTTPException(500, f"Prediction error: {str(e)}")

    risk = "High" if prob >= 0.7 else "Medium" if prob >= 0.4 else "Low"
    return {
        "churn_probability": round(prob, 4),
        "churn_prediction":  prob >= 0.5,
        "risk_level":        risk,
        "model_used":        mn,
        "features_used":     {"recency": req.recency, "frequency": req.frequency,
                              "monetary": req.monetary, "R_score": rs,
                              "F_score": fs, "M_score": ms, "monetary_freq": monetary_freq}
    }

@app.get("/api/customers")
async def get_custs(limit: int = Query(20, ge=1, le=100)):
    return {"customers": cust_list[:limit], "total": len(cust_list)}

@app.get("/api/recommend/{cid}")
async def recommend(cid: str, top_n: int = Query(5, ge=1, le=10)):
    if cid not in cat_matrix.index: raise HTTPException(404, "Not found")
    sc = sim_df[cid].drop(cid).sort_values(ascending=False).head(10)
    already = set(cat_matrix.loc[cid][cat_matrix.loc[cid]>0].index)
    recs = {}
    for sid, sv in sc.items():
        for cat in cat_matrix.columns:
            if cat not in already and cat_matrix.loc[sid, cat] > 0:
                recs[cat] = recs.get(cat,0) + sv
    top = sorted(recs.items(), key=lambda x: -x[1])[:top_n]
    return {"customer_id": cid, "already_purchased": list(already)[:5],
            "recommendations": [{"category":k,"score":round(v,4)} for k,v in top]}

# ── SQL helpers ───────────────────────────────────────────────────────────────
def run_sql(sql: str):
    conn = sqlite3.connect(DB)
    try:
        cur  = conn.execute(sql)
        cols = [d[0] for d in (cur.description or [])]
        rows = cur.fetchmany(50)
        return cols, [list(r) for r in rows]
    except Exception as e:
        raise RuntimeError(str(e))
    finally:
        conn.close()

def extract_sql(txt: str) -> Optional[str]:
    m = re.search(r"```sql\s*(.*?)\s*```", txt, re.DOTALL|re.IGNORECASE)
    if m: return m.group(1).strip()
    m = re.search(r"(SELECT\s+.+?;)", txt, re.DOTALL|re.IGNORECASE)
    if m: return m.group(1).strip()
    return None

# ── CHAT ──────────────────────────────────────────────────────────────────────
@app.post("/api/chat")
async def chat(req: ChatReq):
    q   = req.question.strip()
    cli = OAI["client"]

    if not cli:
        err = OAI.get("error", "Unknown error")
        return {
            "question": q,
            "answer":  (f"⚠️ **OpenAI chưa kết nối.**\n\n"
                        f"**Lý do:** {err}\n\n"
                        f"**Cách fix:** Vào ⚙️ API Key → nhập key OpenAI hợp lệ → Lưu & Test."),
            "sql_query": None, "sql_result": None, "mode": "offline",
        }

    msgs = [{"role": "system", "content": SYS}]
    for h in req.history[-8:]: msgs.append(h)
    msgs.append({"role": "user", "content": q})

    try:
        r1  = cli.chat.completions.create(model="gpt-4o-mini", messages=msgs,
                                           temperature=0.3, max_tokens=1500)
        ans = r1.choices[0].message.content
        sql = extract_sql(ans)
        sql_result = None

        if sql and DB.exists():
            try:
                cols, rows = run_sql(sql)
                if rows:
                    sql_result = {"columns": cols, "rows": rows, "count": len(rows)}
                    tbl  = "| " + " | ".join(cols) + " |\n"
                    tbl += "| " + " | ".join(["---"]*len(cols)) + " |\n"
                    for row in rows[:15]:
                        tbl += "| " + " | ".join([str(v)[:40] for v in row]) + " |\n"
                    msgs2 = msgs + [
                        {"role": "assistant", "content": ans},
                        {"role": "user", "content":
                         f"Kết quả SQL ({len(rows)} rows):\n\n{tbl}\n\n"
                         f"Phân tích ngắn gọn (3-4 câu), nêu insight quan trọng nhất, "
                         f"đề xuất hành động nếu phù hợp. Tiếng Việt, **bold** cho số."}
                    ]
                    r2  = cli.chat.completions.create(model="gpt-4o-mini", messages=msgs2,
                                                       temperature=0.35, max_tokens=600)
                    ans = r2.choices[0].message.content
                else:
                    sql_result = {"columns": cols, "rows": [], "count": 0}
            except RuntimeError as e:
                sql_result = {"error": str(e)}
                ans += f"\n\n⚠️ *SQL Error: {e}*"

        return {
            "question": q, "answer": ans, "sql_query": sql,
            "sql_result": sql_result, "mode": "gpt-4o-mini",
            "tokens_used": r1.usage.total_tokens,
        }

    except Exception as e:
        err = str(e)
        print(f"[Chat Error] {traceback.format_exc()}")
        if "401" in err or "authentication" in err.lower() or "api_key" in err.lower():
            OAI["connected"] = False; OAI["client"] = None
            OAI["error"] = "Authentication failed"
            msg = "❌ **API key không hợp lệ hoặc hết hạn.**\n\nVào ⚙️ API Key → nhập key mới."
        elif "429" in err or "quota" in err.lower() or "rate" in err.lower():
            msg = "⚠️ **Rate limit hoặc hết quota.**\n\nThử lại sau vài giây, hoặc kiểm tra billing tại platform.openai.com"
        elif "connection" in err.lower() or "timeout" in err.lower():
            msg = "🌐 **Không kết nối được OpenAI.**\n\nKiểm tra internet và thử lại."
        else:
            msg = f"❌ Lỗi: {err}"
        return {"question": q, "answer": msg, "sql_query": None, "sql_result": None, "mode": "error"}

@app.on_event("startup")
async def on_startup():
    print(f"[v3] OpenAI: {'OK' if OAI['connected'] else 'FAILED — '+str(OAI['error'])}")
    print(f"[v3] XGBoost: {'OK' if XGB_OK else 'NOT INSTALLED'}")
    print(f"[v3] DB: {'OK '+str(round(DB.stat().st_size/1e6,1))+'MB' if DB.exists() else 'MISSING'}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
