import { useState, useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function DashboardStats() {
  const [stats, setStats] = useState(null);
  const [savingsTick, setSavingsTick] = useState(false);

  const fetchStats = async () => {
    try {
      const res = await fetch(`${API_URL}/stats`);
      const data = await res.json();

      setStats((prev) => {
        if (prev && data.total_savings !== prev.total_savings) {
          setSavingsTick(true);
          setTimeout(() => setSavingsTick(false), 500);
        }
        return data;
      });
    } catch (err) {
      console.error('Failed to fetch stats:', err);
    }
  };

  useEffect(() => {
    fetchStats();
    const interval = setInterval(fetchStats, 5000);
    return () => clearInterval(interval);
  }, []);

  if (!stats) return null;

  const chartData = [
    { name: 'High', value: stats.risk_distribution.high, color: '#ef4444' },
    { name: 'Medium', value: stats.risk_distribution.medium, color: '#f59e0b' },
    { name: 'Low', value: stats.risk_distribution.low, color: '#10b981' },
  ];

  return (
    <>
      {/* Savings hero */}
      <div className="savings-hero">
        <div>
          <div className={`savings-amount ${savingsTick ? 'savings-tick' : ''}`}>
            ₹{stats.total_savings.toLocaleString('en-IN')}
          </div>
          <div className="savings-label">Total savings from interventions</div>
        </div>
        <div className="savings-icon">🛡️</div>
      </div>

      {/* Stats grid */}
      <div className="stats-grid">
        <div className="stat-card stat-card--blue">
          <div className="stat-card-icon">📦</div>
          <div className="stat-card-value">{stats.total_orders}</div>
          <div className="stat-card-label">Orders Scored</div>
        </div>
        <div className="stat-card stat-card--amber">
          <div className="stat-card-icon">⚡</div>
          <div className="stat-card-value">{stats.interventions_sent}</div>
          <div className="stat-card-label">Interventions</div>
        </div>
        <div className="stat-card stat-card--emerald">
          <div className="stat-card-icon">✅</div>
          <div className="stat-card-value">{stats.confirmed_orders}</div>
          <div className="stat-card-label">Confirmed</div>
        </div>
        <div className="stat-card stat-card--purple">
          <div className="stat-card-icon">📊</div>
          <div className="stat-card-value">{stats.today_orders}</div>
          <div className="stat-card-label">Today</div>
        </div>
      </div>

      {/* Risk distribution chart */}
      <div className="card">
        <div className="card-header">
          <span className="card-title">Risk Distribution</span>
          <span className="card-badge">{stats.total_orders} orders</span>
        </div>
        <div className="chart-container">
          <ResponsiveContainer width="100%" height={160}>
            <BarChart data={chartData} layout="vertical" barCategoryGap="20%">
              <XAxis type="number" hide />
              <YAxis
                type="category"
                dataKey="name"
                width={60}
                tick={{ fill: '#9ca3af', fontSize: 12 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  background: '#1f2937',
                  border: '1px solid rgba(255,255,255,0.1)',
                  borderRadius: 8,
                  color: '#f9fafb',
                  fontSize: 13,
                }}
              />
              <Bar dataKey="value" radius={[0, 6, 6, 0]} barSize={24}>
                {chartData.map((entry, index) => (
                  <Cell key={index} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </>
  );
}
