import { NavLink, Outlet } from 'react-router-dom';
import { useRun } from '../lib/RunContext';
import { 
  LayoutDashboard, 
  LineChart, 
  FileText, 
  Sparkles, 
  History, 
  Database, 
  Settings,
  Calendar,
  AlertCircle
} from 'lucide-react';

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/analytics', label: 'Analytics', icon: LineChart },
  { to: '/reports', label: 'Reports', icon: FileText },
  { to: '/advisor', label: 'AI Business Advisor', icon: Sparkles },
  { to: '/history', label: 'Run History', icon: History },
  { to: '/sources', label: 'Data Sources', icon: Database },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export default function Layout() {
  const { selectedRun, runsList, selectRun, loading } = useRun();

  // Get successful runs for the selector dropdown
  const successfulRuns = runsList.filter(r => r.workflow_status === 'success');

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <h1>BI Agent</h1>
          <p>Autonomous Intelligence</p>
        </div>

        {/* Global Run Selector in Sidebar */}
        <div className="sidebar-selector">
          <label htmlFor="global-run-select" className="sidebar-selector-label">
            <Calendar size={12} />
            <span>Active Run Analysis</span>
          </label>
          {loading && !selectedRun ? (
            <div className="sidebar-selector-loading">Loading runs...</div>
          ) : successfulRuns.length === 0 ? (
            <div className="sidebar-selector-empty">
              <AlertCircle size={14} />
              <span>No successful runs</span>
            </div>
          ) : (
            <select
              id="global-run-select"
              className="sidebar-select"
              value={selectedRun?.id || ''}
              onChange={(e) => selectRun(e.target.value)}
            >
              {successfulRuns.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.filename.replace('daily_', '')} ({new Date(r.created_at).toLocaleDateString()})
                </option>
              ))}
            </select>
          )}
        </div>

        <nav className="sidebar-nav">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `nav-link ${isActive ? 'active' : ''}`
              }
            >
              <Icon size={18} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        
        <div className="sidebar-footer">
          <p>v2.0.0 · Supabase Cloud</p>
        </div>
      </aside>
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
}
