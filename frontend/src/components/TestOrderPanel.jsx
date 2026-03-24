import { useState } from 'react';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function TestOrderPanel({ onOrderScored }) {
  const [form, setForm] = useState({
    pincode: '',
    order_value: '',
    is_new_customer: 1,
    payment_mode: 'COD',
    customer_name: '',
  });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [confirming, setConfirming] = useState(false);
  const [confirmed, setConfirmed] = useState(false);

  const presets = [
    { label: 'High Risk', pincode: '828401', order_value: '199', is_new_customer: 1, payment_mode: 'COD', customer_name: 'Rahul Yadav' },
    { label: 'Medium Risk', pincode: '302001', order_value: '650', is_new_customer: 1, payment_mode: 'COD', customer_name: 'Sneha Gupta' },
    { label: 'Low Risk', pincode: '400001', order_value: '1800', is_new_customer: 0, payment_mode: 'Prepaid', customer_name: 'Priya Patel' },
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.pincode || !form.order_value) return;

    setLoading(true);
    setResult(null);
    setConfirmed(false);

    try {
      const res = await fetch(`${API_URL}/score-order`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...form,
          pincode: parseInt(form.pincode),
          order_value: parseInt(form.order_value),
          customer_name: form.customer_name || 'Test Customer',
        }),
      });
      const data = await res.json();
      setResult(data);
      if (onOrderScored) onOrderScored(data);
    } catch (err) {
      console.error('Score failed:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleConfirm = async () => {
    if (!result) return;
    setConfirming(true);
    try {
      await fetch(`${API_URL}/orders/${result.order_id}/confirm`, { method: 'POST' });
      setConfirmed(true);
      if (onOrderScored) onOrderScored(null); // trigger refresh
    } catch (err) {
      console.error('Confirm failed:', err);
    } finally {
      setConfirming(false);
    }
  };

  const applyPreset = (preset) => {
    setForm({
      pincode: preset.pincode,
      order_value: preset.order_value,
      is_new_customer: preset.is_new_customer,
      payment_mode: preset.payment_mode,
      customer_name: preset.customer_name,
    });
    setResult(null);
    setConfirmed(false);
  };

  const getInterventionCard = () => {
    if (!result) return null;

    if (result.risk_tier === 'HIGH') {
      return (
        <div className="intervention-card intervention-card--whatsapp">
          <div className="intervention-header">
            <span className="intervention-icon">💬</span>
            <span className="intervention-title">WhatsApp Confirmation Sent</span>
          </div>
          <div className="intervention-body">
            <div className="intervention-score">
              <div className="score-circle score-circle--high">
                {(result.risk_score * 100).toFixed(0)}%
              </div>
              <div className="score-details">
                <h4>High Risk — Intervention Triggered</h4>
                <p>Order {result.order_id} flagged for confirmation</p>
              </div>
            </div>
            <div className="whatsapp-message">
              <p>
                🙏 Hi {result.customer_name}! Your order #{result.order_id} (₹{result.order_value}) is being processed.
                Do you confirm this order? Please reply YES or NO.
              </p>
            </div>
            {renderReasons()}
            {!confirmed ? (
              <button className="btn-confirm" onClick={handleConfirm} disabled={confirming}>
                {confirming ? 'Confirming...' : ' Mark as Confirmed'}
              </button>
            ) : (
              <button className="btn-confirm" disabled style={{ background: 'var(--accent-emerald)' }}>
                 Confirmed — Savings Updated!
              </button>
            )}
          </div>
        </div>
      );
    }

    if (result.risk_tier === 'MEDIUM') {
      return (
        <div className="intervention-card intervention-card--prepay">
          <div className="intervention-header">
            <span className="intervention-icon">💳</span>
            <span className="intervention-title">Prepay Offer Sent</span>
          </div>
          <div className="intervention-body">
            <div className="intervention-score">
              <div className="score-circle score-circle--medium">
                {(result.risk_score * 100).toFixed(0)}%
              </div>
              <div className="score-details">
                <h4>Medium Risk — Prepay Nudge</h4>
                <p>Offering ₹{Math.round(result.order_value * 0.05)} discount for prepaid</p>
              </div>
            </div>
            <div className="whatsapp-message">
              <p>
                🎉 {result.customer_name}, get ₹{Math.round(result.order_value * 0.05)} off on your order!
                Pay online now and save. Offer valid for 30 mins ⏰
              </p>
            </div>
            {renderReasons()}
            {!confirmed ? (
              <button className="btn-confirm" onClick={handleConfirm} disabled={confirming}>
                {confirming ? 'Confirming...' : ' Mark as Confirmed'}
              </button>
            ) : (
              <button className="btn-confirm" disabled style={{ background: 'var(--accent-emerald)' }}>
                 Confirmed — Savings Updated!
              </button>
            )}
          </div>
        </div>
      );
    }

    return (
      <div className="intervention-card intervention-card--safe">
        <div className="intervention-header">
          <span className="intervention-icon">✅</span>
          <span className="intervention-title">Dispatched Safely</span>
        </div>
        <div className="intervention-body">
          <div className="intervention-score">
            <div className="score-circle score-circle--low">
              {(result.risk_score * 100).toFixed(0)}%
            </div>
            <div className="score-details">
              <h4>Low Risk — No Intervention Needed</h4>
              <p>Order {result.order_id} dispatched with confidence</p>
            </div>
          </div>
          {renderReasons()}
        </div>
      </div>
    );
  };

  const renderReasons = () => {
    if (!result?.reasons?.length) return null;
    return (
      <div className="shap-reasons">
        <div className="shap-reasons-title">🔍 AI Risk Factors</div>
        {result.reasons.map((r, i) => (
          <div key={i} className="shap-reason">
            <span className="shap-reason-icon">{r.impact > 0 ? '📈' : '📉'}</span>
            <span className="shap-reason-text">{r.description}</span>
            <span
              className={`shap-reason-impact ${
                r.impact > 0 ? 'shap-reason-impact--positive' : 'shap-reason-impact--negative'
              }`}
            >
              {r.impact > 0 ? '+' : ''}{(r.impact * 100).toFixed(0)}%
            </span>
          </div>
        ))}
      </div>
    );
  };

  return (
    <div className="test-panel">
      <div className="test-panel-header">
        <span>🧪</span>
        <h3>Place Test Order</h3>
      </div>
      <div className="test-panel-body">
        {/* Presets */}
        <div style={{ display: 'flex', gap: '6px', marginBottom: '16px', flexWrap: 'wrap' }}>
          {presets.map((p, i) => (
            <button
              key={i}
              onClick={() => applyPreset(p)}
              style={{
                padding: '5px 10px',
                fontSize: '0.72rem',
                background: 'var(--bg-glass)',
                border: '1px solid var(--border-subtle)',
                borderRadius: 'var(--radius-full)',
                color: 'var(--text-secondary)',
                cursor: 'pointer',
                fontFamily: 'var(--font-family)',
                transition: 'all 150ms ease',
              }}
              onMouseEnter={(e) => (e.target.style.borderColor = 'var(--border-active)')}
              onMouseLeave={(e) => (e.target.style.borderColor = 'var(--border-subtle)')}
            >
              {p.label}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Customer Name</label>
            <input
              className="form-input"
              type="text"
              placeholder="Rahul Yadav"
              value={form.customer_name}
              onChange={(e) => setForm({ ...form, customer_name: e.target.value })}
            />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label className="form-label">Pincode</label>
              <input
                className="form-input"
                type="number"
                placeholder="828401"
                value={form.pincode}
                onChange={(e) => setForm({ ...form, pincode: e.target.value })}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label">Order Value (₹)</label>
              <input
                className="form-input"
                type="number"
                placeholder="199"
                value={form.order_value}
                onChange={(e) => setForm({ ...form, order_value: e.target.value })}
                required
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-group">
              <label className="form-label">Customer Type</label>
              <div className="toggle-group">
                <button
                  type="button"
                  className={`toggle-btn ${form.is_new_customer === 1 ? 'active' : ''}`}
                  onClick={() => setForm({ ...form, is_new_customer: 1 })}
                >
                  New
                </button>
                <button
                  type="button"
                  className={`toggle-btn ${form.is_new_customer === 0 ? 'active' : ''}`}
                  onClick={() => setForm({ ...form, is_new_customer: 0 })}
                >
                  Regular
                </button>
              </div>
            </div>
            <div className="form-group">
              <label className="form-label">Payment</label>
              <div className="toggle-group">
                <button
                  type="button"
                  className={`toggle-btn ${form.payment_mode === 'COD' ? 'active' : ''}`}
                  onClick={() => setForm({ ...form, payment_mode: 'COD' })}
                >
                  COD
                </button>
                <button
                  type="button"
                  className={`toggle-btn ${form.payment_mode === 'Prepaid' ? 'active' : ''}`}
                  onClick={() => setForm({ ...form, payment_mode: 'Prepaid' })}
                >
                  Prepaid
                </button>
              </div>
            </div>
          </div>

          <button className="btn-score" type="submit" disabled={loading}>
            {loading && <span className="spinner" />}
            {loading ? 'Scoring...' : '⚡ Score Order'}
          </button>
        </form>

        {getInterventionCard()}
      </div>
    </div>
  );
}
