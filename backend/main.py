"""
main.py
FastAPI backend with 2 core endpoints:
  POST /score-order  → returns risk_score, risk_tier, intervention_type, reasons[]
  GET  /orders       → returns last 50 scored orders from SQLite
"""

import os
import json
import sqlite3
import datetime
import numpy as np
import pandas as pd
import joblib
import shap
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional

# ──────────────────────────────────────────────
# Global references (loaded on startup)
# ──────────────────────────────────────────────
model = None
explainer = None
le_tier = None
le_payment = None
le_category = None
features = None
feature_display_names = None

DB_PATH = os.getenv("DB_PATH", "data/orders.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT UNIQUE,
            customer_name TEXT,
            pincode INTEGER,
            pincode_tier TEXT,
            is_new_customer INTEGER,
            order_value INTEGER,
            payment_mode TEXT,
            order_hour INTEGER,
            discount_pct REAL,
            category TEXT,
            address_score REAL,
            past_orders INTEGER,
            past_rto_count INTEGER,
            risk_score REAL,
            risk_tier TEXT,
            intervention_type TEXT,
            reasons TEXT,
            status TEXT DEFAULT 'scored',
            savings REAL DEFAULT 0,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model, explainer, le_tier, le_payment, le_category, features, feature_display_names
    # Load model + encoders
    model = joblib.load("models/model.pkl")
    le_tier = joblib.load("models/le_tier.pkl")
    le_payment = joblib.load("models/le_payment.pkl")
    le_category = joblib.load("models/le_category.pkl")
    features = joblib.load("models/features.pkl")
    feature_display_names = joblib.load("models/feature_display_names.pkl")
    explainer = shap.TreeExplainer(model)
    init_db()
    print("✅ Model loaded, DB initialized")
    yield


app = FastAPI(title="RTO Risk Scorer", version="1.0.0", lifespan=lifespan)

# CORS — allow all for hackathon
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ──────────────────────────────────────────────
# Schemas
# ──────────────────────────────────────────────
class OrderInput(BaseModel):
    customer_name: Optional[str] = "Test Customer"
    pincode: int = Field(..., examples=[828401])
    order_value: int = Field(..., ge=100, le=10000, examples=[199])
    is_new_customer: int = Field(..., ge=0, le=1, examples=[1])
    payment_mode: str = Field(default="COD", examples=["COD"])
    order_hour: Optional[int] = Field(default=None, ge=0, le=23)
    discount_pct: Optional[float] = Field(default=10.0, ge=0, le=100)
    category: Optional[str] = Field(default="fashion")
    address_score: Optional[float] = Field(default=0.8, ge=0.0, le=1.0)
    past_orders: Optional[int] = Field(default=None)
    past_rto_count: Optional[int] = Field(default=None)


class OrderResponse(BaseModel):
    order_id: str
    risk_score: float
    risk_tier: str
    intervention_type: str
    reasons: list[dict]
    customer_name: str
    pincode: int
    order_value: int
    status: str


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────
PINCODE_TIER_MAP = {
    # Urban Tier-1 cities
    110001: "urban", 400001: "urban", 560001: "urban", 600001: "urban", 500001: "urban",
    # Semi-urban Tier-2 cities
    226001: "semi_urban", 302001: "semi_urban", 380001: "semi_urban", 440001: "semi_urban", 462001: "semi_urban",
    # Rural Tier-3/4
    828401: "rural", 743101: "rural", 841301: "rural", 685001: "rural", 795001: "rural",
}

INDIAN_NAMES = [
    "Aarav Sharma", "Priya Patel", "Rohit Kumar", "Sneha Gupta", "Vikram Singh",
    "Ananya Reddy", "Karthik Nair", "Divya Joshi", "Arjun Mehta", "Neha Verma",
    "Rahul Yadav", "Pooja Iyer", "Amit Dubey", "Riya Chopra", "Deepak Thakur",
]


def classify_pincode(pincode: int) -> str:
    if pincode in PINCODE_TIER_MAP:
        return PINCODE_TIER_MAP[pincode]
    # Heuristic: first digit grouping
    first_two = pincode // 10000
    if first_two in [11, 40, 56, 60, 50]:
        return "urban"
    elif first_two in [22, 30, 38, 44, 46]:
        return "semi_urban"
    return "rural"


def get_risk_tier(score: float) -> tuple[str, str]:
    if score >= 0.7:
        return "HIGH", "whatsapp_confirm"
    elif score >= 0.4:
        return "MEDIUM", "prepay_offer"
    else:
        return "LOW", "none"


def generate_order_id() -> str:
    import random
    return f"ORD-{datetime.datetime.now().strftime('%m%d')}-{random.randint(1000, 9999)}"


# ──────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────
@app.post("/score-order", response_model=OrderResponse)
async def score_order(order: OrderInput):
    # Resolve derived features
    tier = classify_pincode(order.pincode)
    hour = order.order_hour if order.order_hour is not None else datetime.datetime.now().hour
    past = order.past_orders if order.past_orders is not None else (0 if order.is_new_customer else 5)
    rto_count = order.past_rto_count if order.past_rto_count is not None else (0 if order.is_new_customer else 1)

    # Encode
    try:
        tier_enc = le_tier.transform([tier])[0]
    except ValueError:
        tier_enc = le_tier.transform(["rural"])[0]

    try:
        payment_enc = le_payment.transform([order.payment_mode])[0]
    except ValueError:
        payment_enc = le_payment.transform(["COD"])[0]

    try:
        cat_enc = le_category.transform([order.category])[0]
    except ValueError:
        cat_enc = le_category.transform(["fashion"])[0]

    # Build feature vector
    X = pd.DataFrame([{
        "pincode_tier_enc": tier_enc,
        "is_new_customer": order.is_new_customer,
        "order_value": order.order_value,
        "payment_mode_enc": payment_enc,
        "order_hour": hour,
        "discount_pct": order.discount_pct or 10.0,
        "category_enc": cat_enc,
        "address_score": order.address_score,
        "past_orders": past,
        "past_rto_count": rto_count,
    }])

    # Predict
    risk_score = float(model.predict_proba(X)[:, 1][0])
    
    # Priority Rule: Prepaid is always safe to dispatch
    if order.payment_mode.lower() == "prepaid":
        risk_score = min(risk_score, 0.05)
        risk_tier, intervention_type = "LOW", "none"
    else:
        risk_tier, intervention_type = get_risk_tier(risk_score)

    # SHAP reasons
    shap_values = explainer.shap_values(X)
    feature_impacts = sorted(
        zip(features, shap_values[0]),
        key=lambda x: abs(x[1]),
        reverse=True,
    )
    reasons = []
    for feat, impact in feature_impacts[:3]:
        direction = "increases" if impact > 0 else "decreases"
        pct = abs(impact) * 100
        reasons.append({
            "feature": feature_display_names[feat],
            "impact": round(float(impact), 4),
            "description": f"{feature_display_names[feat]} {direction} risk by {pct:.0f}%"
        })

    # Save to DB
    order_id = generate_order_id()
    conn = get_db()
    conn.execute("""
        INSERT INTO orders (order_id, customer_name, pincode, pincode_tier, is_new_customer,
                            order_value, payment_mode, order_hour, discount_pct, category,
                            address_score, past_orders, past_rto_count, risk_score, risk_tier, intervention_type, reasons,
                            status, savings, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        order_id, order.customer_name, order.pincode, tier, order.is_new_customer,
        order.order_value, order.payment_mode, hour, order.discount_pct or 10.0, order.category,
        order.address_score, past, rto_count, round(risk_score, 4), risk_tier, intervention_type, json.dumps(reasons),
        "intervention_sent" if risk_tier in ["HIGH", "MEDIUM"] else "dispatched",
        0, datetime.datetime.now().isoformat(),
    ))
    conn.commit()
    conn.close()

    return OrderResponse(
        order_id=order_id,
        risk_score=round(risk_score, 4),
        risk_tier=risk_tier,
        intervention_type=intervention_type,
        reasons=reasons,
        customer_name=order.customer_name,
        pincode=order.pincode,
        order_value=order.order_value,
        status="intervention_sent" if risk_tier in ["HIGH", "MEDIUM"] else "dispatched",
    )


@app.get("/orders")
async def get_orders(limit: int = 50):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM orders ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()

    orders = []
    for row in rows:
        order = dict(row)
        order["reasons"] = json.loads(order["reasons"]) if order["reasons"] else []
        orders.append(order)
    return {"orders": orders, "count": len(orders)}


@app.post("/orders/{order_id}/confirm")
async def confirm_order(order_id: str):
    """Mark order as confirmed — updates savings counter."""
    conn = get_db()
    row = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Order not found")

    order = dict(row)
    if order["status"] == "confirmed":
        conn.close()
        return {"message": "Already confirmed", "savings": order["savings"]}

    # Savings = order value * risk_score (weighted by how likely it was to be RTO)
    savings = round(order["order_value"] * order["risk_score"], 2)
    conn.execute(
        "UPDATE orders SET status = 'confirmed', savings = ? WHERE order_id = ?",
        (savings, order_id)
    )
    conn.commit()
    conn.close()
    return {"message": "Order confirmed", "order_id": order_id, "savings": savings}


@app.get("/stats")
async def get_stats():
    """Dashboard summary stats."""
    conn = get_db()
    today = datetime.date.today().isoformat()

    total_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    today_orders = conn.execute(
        "SELECT COUNT(*) FROM orders WHERE created_at LIKE ?", (f"{today}%",)
    ).fetchone()[0]
    interventions = conn.execute(
        "SELECT COUNT(*) FROM orders WHERE intervention_type != 'none'"
    ).fetchone()[0]
    total_savings = conn.execute(
        "SELECT COALESCE(SUM(savings), 0) FROM orders WHERE status = 'confirmed'"
    ).fetchone()[0]
    confirmed = conn.execute(
        "SELECT COUNT(*) FROM orders WHERE status = 'confirmed'"
    ).fetchone()[0]

    # Risk distribution
    high = conn.execute("SELECT COUNT(*) FROM orders WHERE risk_tier = 'HIGH'").fetchone()[0]
    medium = conn.execute("SELECT COUNT(*) FROM orders WHERE risk_tier = 'MEDIUM'").fetchone()[0]
    low = conn.execute("SELECT COUNT(*) FROM orders WHERE risk_tier = 'LOW'").fetchone()[0]

    conn.close()
    return {
        "total_orders": total_orders,
        "today_orders": today_orders,
        "interventions_sent": interventions,
        "total_savings": round(total_savings, 2),
        "confirmed_orders": confirmed,
        "risk_distribution": {"high": high, "medium": medium, "low": low},
    }


@app.get("/health")
async def health():
    return {"status": "ok", "model_loaded": model is not None}
