import { Link } from 'react-router-dom';
import { ChevronRight, ArrowLeft } from 'lucide-react';

interface ReaderHeaderProps {
  filename: string;
  runId: string;
}

export default function ReaderHeader({ filename, runId }: ReaderHeaderProps) {
  return (
    <div style={{ marginBottom: 'var(--space-6)' }}>
      {/* Breadcrumbs */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)', marginBottom: 'var(--space-4)' }}>
        <Link to="/" style={{ color: 'var(--text-muted)', textDecoration: 'none' }}>Dashboard</Link>
        <ChevronRight size={10} />
        <Link to="/reports" style={{ color: 'var(--text-muted)', textDecoration: 'none' }}>Reports</Link>
        <ChevronRight size={10} />
        <span style={{ color: 'var(--text-secondary)' }}>{filename}</span>
        <ChevronRight size={10} />
        <span style={{ color: 'var(--accent-primary)', fontWeight: 600 }}>Run #{runId.slice(0, 8)}</span>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-4)' }}>
        <Link to="/reports" style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center', width: '32px', height: '32px', borderRadius: '50%', border: '1px solid var(--glass-border)', color: 'var(--text-secondary)' }}>
          <ArrowLeft size={16} />
        </Link>
        <div>
          <h2 style={{ fontSize: 'var(--font-size-2xl)', fontWeight: 800 }}>{filename}</h2>
          <p style={{ color: 'var(--text-muted)', fontSize: 'var(--font-size-xs)' }}>
            Run ID: <code style={{ color: 'var(--accent-primary)' }}>{runId}</code>
          </p>
        </div>
      </div>
    </div>
  );
}
