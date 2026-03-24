# RTO Shield 🛡️

**RTO Shield** is an AI-powered Risk Management Dashboard built for a 3-day hackathon. It predicts the likelihood of Return-To-Origin (RTO) for e-commerce orders in real-time and automatically triggers dynamic interventions (like WhatsApp confirmations or Prepay discounts) to save revenue.

---

## 🏗️ Architecture

The project is split into two distinct services:
1. **Backend** (Python / FastAPI / XGBoost)
2. **Frontend** (React / Vite / Tailwind)

### Tech Stack
* **AI Model:** XGBoost Classifier (AUC ~0.80) trained on a synthetic dataset of 50,000 orders.
* **Explainability:** SHAP (SHapley Additive exPlanations) to explain *why* an order was flagged.
* **Backend:** FastAPI, SQLite, Pandas, Scikit-learn.
* **Frontend:** React, Vite, Recharts, Vanilla CSS with Glassmorphism design.

---

## ✨ Features

* **Real-time AI Scoring:** Predicts RTO probability instantly using 10 features (Pincode Tier, Order Value, Past RTO History, Address Score, etc.).
* **Dynamic Interventions:**
  * 🔴 **High Risk (>70%):** Triggers a WhatsApp confirmation flow.
  * 🟡 **Medium Risk (40-70%):** Triggers a Prepaid Discount Offer (Nudge).
  * 🟢 **Low Risk (<40% or Prepaid):** Dispatched Safely immediately.
* **SHAP Risk Factors:** Transparently shows exactly which behaviors increased or decreased the risk score for every single order.
* **Live Order Feed:** A real-time updating dashboard table of incoming orders.
* **Savings Tracker:** Calculates revenue saved when high-risk interventions successfully confirm the order.

---

## 🚀 How to Run Locally

You will need two terminal windows to run both the backend API and the frontend dashboard.

### 1. Start the Backend API

Make sure you have Python 3.10+ installed.

```bash
# Navigate to the backend folder
cd backend

# Install dependencies
pip install -r requirements.txt

# (Optional) Re-generate data, retrain the model, and seed the database
python generate_data.py
python train_model.py
python seed_db.py

# Start the FastAPI server
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
*The API will be available at `http://localhost:8000`.*
*You can view the interactive API docs at `http://localhost:8000/docs`.*

### 2. Start the Frontend Dashboard

Make sure you have Node.js (v18+) installed.

```bash
# Navigate to the frontend folder
cd frontend

# Install dependencies
npm install

# Start the Vite development server
npm run dev
```
*The dashboard will automatically open at `http://localhost:5173`.*

---

## 🧪 How to Use the Demo

1. Open the dashboard at `http://localhost:5173`.
2. Observe the **Live Order Feed** and **Dashboard Stats** (which poll the database every 10 seconds).
3. Use the **Test Order Panel** on the right side:
   * Click one of the quick presets: `High Risk`, `Medium Risk`, or `Low Risk`.
   * Click **⚡ Score Order**.
   * Watch the AI evaluate the order and instantly generate an Intervention Card with SHAP explanations.
4. Click **Mark as Confirmed** on High/Medium risk cards to see the "Total Savings" counter on the dashboard update in real-time!

---

## 📁 Repository Structure

```text
Hack-hustle/
├── backend/                  # FastAPI Backend Service
│   ├── data/                 # SQLite Database and synthetic CSVs
│   ├── models/               # Saved XGBoost models & Encoders
│   ├── generate_data.py      # Generates 50k row synthetic dataset
│   ├── train_model.py        # Trains the XGBoost model
│   ├── seed_db.py            # Pre-populates SQLite with 100 demo orders
│   ├── main.py               # FastAPI application and endpoints
│   └── requirements.txt      # Python dependencies
│
└── frontend/                 # React Application
    ├── public/
    ├── src/
    │   ├── components/
    │   │   ├── DashboardStats.jsx   # Top metric cards & Recharts graph
    │   │   ├── OrderFeed.jsx        # Live scrolling order table
    │   │   └── TestOrderPanel.jsx   # The interactive scoring form
    │   ├── App.jsx              # Main Layout
    │   └── index.css            # Global UI styling & Glassmorphism
    ├── package.json
    └── vite.config.js
```
