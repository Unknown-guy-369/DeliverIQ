import { useState, useEffect, useRef } from 'react';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function OrderFeed() {
  const [orders, setOrders] = useState([]);
  const [newOrderIds, setNewOrderIds] = useState(new Set());
  const prevOrderIdsRef = useRef(new Set());

  const fetchOrders = async () => {
    try {
      const res = await fetch(`${API_URL}/orders?limit=50`);
      const data = await res.json();

      // Detect new orders for animation
      const currentIds = new Set(data.orders.map((o) => o.order_id));
      const prevIds = prevOrderIdsRef.current;
      const freshIds = new Set();
      currentIds.forEach((id) => {
        if (!prevIds.has(id)) freshIds.add(id);
      });

      if (freshIds.size > 0 && prevIds.size > 0) {
        setNewOrderIds(freshIds);
        setTimeout(() => setNewOrderIds(new Set()), 600);
      }

      prevOrderIdsRef.current = currentIds;
      setOrders(data.orders);
    } catch (err) {
      console.error('Failed to fetch orders:', err);
    }
  };

  useEffect(() => {
    fetchOrders();
    const interval = setInterval(fetchOrders, 10000);
    return () => clearInterval(interval);
  }, []);

  const getRiskBadge = (tier) => {
    const cls = `risk-badge risk-badge--${tier.toLowerCase()}`;
    const icons = { HIGH: '🔴', MEDIUM: '🟡', LOW: '🟢' };
    return (
      <span className={cls}>
        {icons[tier]} {tier}
      </span>
    );
  };

  const getStatusBadge = (status) => {
    const map = {
      dispatched: { cls: 'status-badge--dispatched', label: 'Dispatched', icon: '✅' },
      intervention_sent: { cls: 'status-badge--intervention', label: 'Intervened', icon: '⚡' },
      confirmed: { cls: 'status-badge--confirmed', label: 'Confirmed', icon: '💰' },
      scored: { cls: 'status-badge--intervention', label: 'Scored', icon: '📊' },
    };
    const info = map[status] || map.scored;
    return (
      <span className={`status-badge ${info.cls}`}>
        {info.icon} {info.label}
      </span>
    );
  };

  return (
    <div className="card">
      <div className="card-header">
        <span className="card-title">Live Order Risk Feed</span>
        <span className="card-badge">Polling every 10s</span>
      </div>
      <div className="order-table-wrapper">
        <table className="order-table">
          <thead>
            <tr>
              <th>Order</th>
              <th>Customer</th>
              <th>Pincode</th>
              <th>Value</th>
              <th>Risk</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {orders.map((order) => (
              <tr
                key={order.order_id}
                className={newOrderIds.has(order.order_id) ? 'order-row-enter' : ''}
              >
                <td>
                  <span className="order-id">{order.order_id}</span>
                </td>
                <td>{order.customer_name}</td>
                <td>{order.pincode}</td>
                <td>₹{order.order_value.toLocaleString('en-IN')}</td>
                <td>{getRiskBadge(order.risk_tier)}</td>
                <td>{getStatusBadge(order.status)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
