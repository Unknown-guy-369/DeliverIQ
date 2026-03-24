"""
seed_db.py
Pre-populates the SQLite database with 100 realistic demo orders
across all risk tiers so the dashboard never looks empty.
Run this before every demo.
"""

import os
import sys
import json
import random
import sqlite3
import datetime
import numpy as np
import pandas as pd
import joblib
import shap

random.seed(42)
np.random.seed(42)

DB_PATH = os.getenv("DB_PATH", "data/orders.db")

# Load model + encoders
model = joblib.load("models/model.pkl")
le_tier = joblib.load("models/le_tier.pkl")
le_payment = joblib.load("models/le_payment.pkl")
le_category = joblib.load("models/le_category.pkl")
features = joblib.load("models/features.pkl")
feature_display_names = joblib.load("models/feature_display_names.pkl")
explainer = shap.TreeExplainer(model)

NAMES = [
    "Aarav Sharma", "Priya Patel", "Rohit Kumar", "Sneha Gupta", "Vikram Singh",
    "Ananya Reddy", "Karthik Nair", "Divya Joshi", "Arjun Mehta", "Neha Verma",
    "Rahul Yadav", "Pooja Iyer", "Amit Dubey", "Riya Chopra", "Deepak Thakur",
    "Sanya Mishra", "Manish Tiwari", "Kavita Saxena", "Rajesh Pandey", "Meera Bose",
    "Suresh Nair", "Lakshmi Rao", "Ganesh Pillai", "Fatima Khan", "Harish Menon",
]

URBAN_PINCODES = [110001, 400001, 560001, 600001, 500001]
SEMI_URBAN_PINCODES = [226001, 302001, 380001, 440001, 462001]
RURAL_PINCODES = [828401, 743101, 841301, 685001, 795001]

CATEGORIES = ["fashion", "electronics", "beauty", "home", "food"]
PAYMENT_MODES = ["COD", "Prepaid"]

PINCODE_TIER = {}
for p in URBAN_PINCODES: PINCODE_TIER[p] = "urban"
for p in SEMI_URBAN_PINCODES: PINCODE_TIER[p] = "semi_urban"
for p in RURAL_PINCODES: PINCODE_TIER[p] = "rural"


def get_risk_tier(score):
    if score >= 0.7:
        return "HIGH", "whatsapp_confirm"
    elif score >= 0.4:
        return "MEDIUM", "prepay_offer"
    else:
        return "LOW", "none"


def create_order(idx):
    # Mix of risk tiers: ~30% high, ~30% medium, ~40% low
    roll = random.random()
    if roll < 0.30:
        # High risk scenario
        pincode = random.choice(RURAL_PINCODES)
        is_new = 1
        value = random.randint(100, 350)
        payment = "COD"
        discount = round(random.uniform(30, 55), 1)
    elif roll < 0.60:
        # Medium risk scenario
        pincode = random.choice(SEMI_URBAN_PINCODES)
        is_new = random.choice([0, 1])
        value = random.randint(300, 900)
        payment = random.choice(PAYMENT_MODES)
        discount = round(random.uniform(10, 35), 1)
    else:
        # Low risk scenario
        pincode = random.choice(URBAN_PINCODES)
        is_new = 0
        value = random.randint(800, 3500)
        payment = "Prepaid"
        discount = round(random.uniform(0, 20), 1)

    tier = PINCODE_TIER[pincode]
    hour = random.randint(8, 22)
    category = random.choice(CATEGORIES)
    address_score = round(random.uniform(0.1, 1.0), 2)
    past_orders = 0 if is_new else random.randint(2, 30)
    past_rto_count = 0 if is_new else random.choice([0, 0, 1, 2])
    customer_name = random.choice(NAMES)

    # Encode and predict
    tier_enc = le_tier.transform([tier])[0]
    payment_enc = le_payment.transform([payment])[0]
    cat_enc = le_category.transform([category])[0]

    X = pd.DataFrame([{
        "pincode_tier_enc": tier_enc,
        "is_new_customer": is_new,
        "order_value": value,
        "payment_mode_enc": payment_enc,
        "order_hour": hour,
        "discount_pct": discount,
        "category_enc": cat_enc,
        "address_score": address_score,
        "past_orders": past_orders,
        "past_rto_count": past_rto_count,
    }])

    risk_score = float(model.predict_proba(X)[:, 1][0])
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

    # Randomly mark some as confirmed (for savings counter)
    if risk_tier in ["HIGH", "MEDIUM"]:
        confirmed = random.random() < 0.6
        status = "confirmed" if confirmed else "intervention_sent"
        savings = round(value * risk_score, 2) if confirmed else 0
    else:
        status = "dispatched"
        savings = 0

    # Spread orders over last 24 hours
    hours_ago = random.uniform(0, 24)
    created_at = (datetime.datetime.now() - datetime.timedelta(hours=hours_ago)).isoformat()

    order_id = f"ORD-{datetime.datetime.now().strftime('%m%d')}-{1000 + idx}"

    return (
        order_id, customer_name, pincode, tier, is_new, value, payment,
        hour, discount, category, address_score, past_orders, past_rto_count, round(risk_score, 4),
        risk_tier, intervention_type, json.dumps(reasons), status, savings, created_at
    )


def main():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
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

    # Clear existing data
    conn.execute("DELETE FROM orders")
    conn.commit()

    print("🌱 Seeding 100 demo orders...")
    for i in range(100):
        order = create_order(i)
        conn.execute("""
            INSERT INTO orders (order_id, customer_name, pincode, pincode_tier, is_new_customer,
                                order_value, payment_mode, order_hour, discount_pct, category,
                                address_score, past_orders, past_rto_count, risk_score, risk_tier, intervention_type, reasons,
                                status, savings, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, order)

    conn.commit()

    # Print summary
    cursor = conn.cursor()
    total = cursor.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    high = cursor.execute("SELECT COUNT(*) FROM orders WHERE risk_tier = 'HIGH'").fetchone()[0]
    medium = cursor.execute("SELECT COUNT(*) FROM orders WHERE risk_tier = 'MEDIUM'").fetchone()[0]
    low = cursor.execute("SELECT COUNT(*) FROM orders WHERE risk_tier = 'LOW'").fetchone()[0]
    savings = cursor.execute("SELECT COALESCE(SUM(savings), 0) FROM orders WHERE status = 'confirmed'").fetchone()[0]
    confirmed = cursor.execute("SELECT COUNT(*) FROM orders WHERE status = 'confirmed'").fetchone()[0]

    conn.close()

    print(f"\n✅ Seeded {total} orders")
    print(f"   🔴 High risk:   {high}")
    print(f"   🟡 Medium risk: {medium}")
    print(f"   🟢 Low risk:    {low}")
    print(f"   ✅ Confirmed:   {confirmed}")
    print(f"   💰 Total savings: ₹{savings:,.2f}")


if __name__ == "__main__":
    main()
