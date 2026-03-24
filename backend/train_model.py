"""
train_model.py
Trains an XGBoost classifier on the synthetic dataset.
Outputs model.pkl and prints AUC + feature importances.
Uses SHAP for per-prediction explainability.
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, classification_report
from sklearn.preprocessing import LabelEncoder
import xgboost as xgb
import shap
import joblib
import os

# Load data
df = pd.read_csv("data/synthetic_orders.csv")

# Encode categoricals
le_tier = LabelEncoder()
le_payment = LabelEncoder()
le_category = LabelEncoder()

df["pincode_tier_enc"] = le_tier.fit_transform(df["pincode_tier"])
df["payment_mode_enc"] = le_payment.fit_transform(df["payment_mode"])
df["category_enc"] = le_category.fit_transform(df["category"])

# Features used for training
FEATURES = [
    "pincode_tier_enc",
    "is_new_customer",
    "order_value",
    "payment_mode_enc",
    "order_hour",
    "discount_pct",
    "category_enc",
    "address_score",
    "past_orders",
    "past_rto_count",
]

# Human-readable feature names for SHAP display
FEATURE_DISPLAY_NAMES = {
    "pincode_tier_enc": "Pincode Tier",
    "is_new_customer": "New Customer",
    "order_value": "Order Value (₹)",
    "payment_mode_enc": "Payment Mode",
    "order_hour": "Order Hour",
    "discount_pct": "Discount %",
    "category_enc": "Product Category",
    "address_score": "Address Score",
    "past_orders": "Past Orders",
    "past_rto_count": "Past RTO Count",
}

X = df[FEATURES]
y = df["is_rto"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

# Train XGBoost with tuned hyperparams
model = xgb.XGBClassifier(
    n_estimators=300,
    max_depth=5,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    min_child_weight=3,
    scale_pos_weight=1,
    use_label_encoder=False,
    eval_metric='auc',
    random_state=42
)

model.fit(X_train, y_train)

# Evaluate
y_pred_proba = model.predict_proba(X_test)[:, 1]
auc = roc_auc_score(y_test, y_pred_proba)
print(f"\n✅ Model AUC: {auc:.4f}")
print(f"\nClassification Report:")
print(classification_report(y_test, (y_pred_proba > 0.5).astype(int)))

# Save model and encoders
os.makedirs("models", exist_ok=True)
joblib.dump(model, "models/model.pkl")
joblib.dump(le_tier, "models/le_tier.pkl")
joblib.dump(le_payment, "models/le_payment.pkl")
joblib.dump(le_category, "models/le_category.pkl")
joblib.dump(FEATURES, "models/features.pkl")
joblib.dump(FEATURE_DISPLAY_NAMES, "models/feature_display_names.pkl")

# Quick SHAP demo to verify explainability works
print("\n🔍 SHAP explainability test (first 3 test predictions):")
explainer = shap.TreeExplainer(model)
shap_values = explainer.shap_values(X_test.iloc[:3])

for i in range(3):
    print(f"\n  Order {i+1} — Predicted RTO prob: {y_pred_proba[i]:.2f}")
    feature_impacts = sorted(
        zip(FEATURES, shap_values[i]),
        key=lambda x: abs(x[1]),
        reverse=True,
    )
    for feat, impact in feature_impacts[:3]:
        direction = "↑" if impact > 0 else "↓"
        print(f"    {FEATURE_DISPLAY_NAMES[feat]}: {direction} {abs(impact):.3f}")

print("\n✅ Model + encoders saved to models/")
