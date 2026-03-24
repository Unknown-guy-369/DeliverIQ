"""
generate_data.py
Generates a synthetic dataset of 50k orders with 10 features.
Uses an additive probability formula for strong RTO signal.
"""

import numpy as np
import pandas as pd
import random

np.random.seed(42)
random.seed(42)

N = 50_000

# --- Feature generation ---

# Pincodes: urban (tier 1), semi-urban (tier 2), rural (tier 3/4)
pincode_tiers = np.random.choice(["urban", "semi_urban", "rural"], size=N, p=[0.35, 0.30, 0.35])
pincodes = []
for tier in pincode_tiers:
    if tier == "urban":
        pincodes.append(np.random.choice([110001, 400001, 560001, 600001, 500001]))
    elif tier == "semi_urban":
        pincodes.append(np.random.choice([226001, 302001, 380001, 440001, 462001]))
    else:
        pincodes.append(np.random.choice([828401, 743101, 841301, 685001, 795001]))
pincodes = np.array(pincodes)

# Customer type
is_new_customer = np.random.choice([0, 1], size=N, p=[0.55, 0.45])

# Order value (₹100 - ₹5000)
order_value = np.round(np.random.lognormal(mean=6.5, sigma=0.7, size=N)).astype(int)
order_value = np.clip(order_value, 100, 5000)

# Payment mode
payment_mode = np.random.choice(["COD", "Prepaid"], size=N, p=[0.55, 0.45])

# Order hour (0-23)
order_hour = np.random.choice(range(24), size=N)

# Discount percentage (0-60)
discount_pct = np.round(np.random.uniform(0, 60, size=N), 1)

# Product category
category = np.random.choice(["fashion", "electronics", "beauty", "home", "food"], size=N, p=[0.35, 0.15, 0.20, 0.15, 0.15])

# Address completeness score
address_score = np.round(np.random.uniform(0.1, 1.0, size=N), 2)

# Past behavior
past_orders = np.where(is_new_customer == 1, 0, np.random.poisson(lam=8, size=N))
past_rto_count = np.random.choice([0, 1, 2, 3], size=N, p=[0.70, 0.18, 0.08, 0.04])
# Cap past RTOs so they don't exceed past orders if returning
past_rto_count = np.where((is_new_customer == 0) & (past_rto_count > past_orders), past_orders, past_rto_count)
past_rto_count = np.where(is_new_customer == 1, 0, past_rto_count)


# --- Build base DataFrame ---
df = pd.DataFrame({
    "pincode": pincodes,
    "pincode_tier": pincode_tiers,
    "is_new_customer": is_new_customer,
    "order_value": order_value,
    "payment_mode": payment_mode,
    "order_hour": order_hour,
    "discount_pct": discount_pct,
    "category": category,
    "address_score": address_score,
    "past_orders": past_orders,
    "past_rto_count": past_rto_count,
})

# --- RTO label generation with strong signal formula ---
def generate_rto_label(row):
    prob = 0.15  # base RTO rate

    # Pincode tier
    if row['pincode_tier'] == 'rural':    prob += 0.35
    elif row['pincode_tier'] == 'semi_urban':  prob += 0.12
    # urban → +0

    # Order value — low value = impulse = higher RTO
    if row['order_value'] < 300:   prob += 0.20
    elif row['order_value'] < 700: prob += 0.10
    elif row['order_value'] > 1500: prob -= 0.08

    # New customer — no history = risky
    if row['is_new_customer']: prob += 0.18

    # Payment mode (added COD signal since it's reality)
    if row['payment_mode'] == 'COD': prob += 0.15
    else: prob -= 0.20

    # Late night orders (11pm–4am) = impulsive
    if row['order_hour'] in [23, 24, 0, 1, 2, 3, 4]:  prob += 0.12

    # Address completeness
    if row['address_score'] < 0.4: prob += 0.15
    elif row['address_score'] > 0.8: prob -= 0.05

    # Past RTO history — strongest predictor
    if row['past_rto_count'] >= 2: prob += 0.25
    elif row['past_rto_count'] == 1: prob += 0.12

    prob = max(0.02, min(0.97, prob))
    return 1 if random.random() < prob else 0

df['is_rto'] = df.apply(generate_rto_label, axis=1)

df.to_csv("data/synthetic_orders.csv", index=False)

print(f"Dataset generated: {len(df)} rows")
print(f"RTO rate: {df['is_rto'].mean():.2%}")
print(f"\nRTO by pincode tier:")
print(df.groupby("pincode_tier")["is_rto"].mean())
print(f"\nRTO by past_rto_count:")
print(df.groupby("past_rto_count")["is_rto"].mean())
