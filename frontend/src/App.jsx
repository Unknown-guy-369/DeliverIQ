import { useState, useCallback } from 'react';
import DashboardStats from './components/DashboardStats';
import OrderFeed from './components/OrderFeed';
import TestOrderPanel from './components/TestOrderPanel';
import './index.css';

function App() {
  const [refreshKey, setRefreshKey] = useState(0);

  const handleOrderScored = useCallback(() => {
    // Trigger a refresh of the order feed and stats
    setRefreshKey((k) => k + 1);
  }, []);

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <div className="app-logo">
          <div className="app-logo-icon">🛡️</div>
          <div>
            <h1>RTO Shield</h1>
            <div className="app-logo-subtitle">AI-Powered RTO Prevention</div>
          </div>
        </div>
        <div className="header-status">
          <span className="status-dot" />
          Model Active
        </div>
      </header>

      {/* Stats */}
      <DashboardStats key={`stats-${refreshKey}`} />

      {/* Main grid */}
      <div className="dashboard-grid" style={{ marginTop: '24px' }}>
        <div className="dashboard-main">
          <OrderFeed key={`feed-${refreshKey}`} />
        </div>
        <div className="dashboard-sidebar">
          <TestOrderPanel onOrderScored={handleOrderScored} />
        </div>
      </div>
    </div>
  );
}

export default App;
