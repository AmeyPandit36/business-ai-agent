import type { RunRecord } from '../../lib/RunContext';
import { Clock } from 'lucide-react';

interface BusinessTimelineProps {
  run: RunRecord | null;
  loading?: boolean;
}

export default function BusinessTimeline({ run, loading }: BusinessTimelineProps) {
  if (loading) {
    return (
      <div className="card skeleton-card animate-pulse" style={{ padding: 'var(--space-6)', height: '260px' }}>
        <div style={{ width: '40%', height: '20px', background: 'var(--bg-input)', marginBottom: '20px' }} />
        {[...Array(5)].map((_, i) => (
          <div key={i} style={{ height: '30px', background: 'var(--bg-input)', marginBottom: '10px' }} />
        ))}
      </div>
    );
  }

  if (!run) {
    return (
      <div className="card" style={{ padding: 'var(--space-6)', textAlign: 'center', color: 'var(--text-muted)' }}>
        No timeline data available.
      </div>
    );
  }

  // Generate mock stage times based on run.created_at
  const baseTime = new Date(run.created_at);
  
  const formatTime = (date: Date) => {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  };

  const timelineEvents = [
    { label: 'Data Ingestion Started', duration: '0.0s', offset: 0, desc: 'Received database transaction update or uploaded CSV.' },
    { label: 'Data Cleaning Complete', duration: '1.2s', offset: 2, desc: 'Deduplicated records, standardized column naming, and casted data types.' },
    { label: 'Data Validation Passed', duration: '0.9s', offset: 3, desc: 'Evaluated 5 structural rules and date alignment schemas.' },
    { label: 'Business Analytics Generated', duration: '2.4s', offset: 5, desc: 'Calculated top lists, margins, customer loyalty rates, and metrics.' },
    { label: 'Executive Advisor Briefing Prepared', duration: '24.1s', offset: 29, desc: 'CBO Agent analyzed performance trends and drafted key insights.' },
    { label: 'Critic Audit Approved', duration: '29.3s', offset: 58, desc: 'Critic Agent reviewed recommendations and approved with confidence.' },
    { label: 'Dashboard & Reports Published', duration: '0.5s', offset: 59, desc: 'Refreshed local application cache and rendered user views.' }
  ];

  return (
    <div className="card" style={{ padding: 'var(--space-6)' }}>
      <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 700, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
        <Clock size={18} style={{ color: 'var(--accent-primary)' }} />
        Business Timeline & Pipeline Durations
      </h3>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)', position: 'relative', paddingLeft: 'var(--space-4)', marginLeft: '12px', borderLeft: '2px solid var(--glass-border)' }}>
        {timelineEvents.map((ev, index) => {
          const stepTime = new Date(baseTime.getTime() + ev.offset * 1000);
          return (
            <div key={index} style={{ position: 'relative', display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: 'var(--space-2)' }}>
              {/* Vertical connector node dot */}
              <div style={{
                position: 'absolute',
                left: '-23px',
                top: '4px',
                width: '12px',
                height: '12px',
                borderRadius: '50%',
                background: index === timelineEvents.length - 1 ? 'var(--success)' : 'var(--accent-primary)',
                border: '2px solid white',
                boxShadow: 'var(--shadow-sm)'
              }} />

              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 600, fontSize: 'var(--font-size-sm)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <span>{ev.label}</span>
                  <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>({ev.duration})</span>
                </div>
                <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-secondary)', marginTop: '2px' }}>
                  {ev.desc}
                </div>
              </div>

              <div style={{ fontSize: 'var(--font-size-xs)', fontWeight: 700, color: 'var(--text-muted)' }}>
                {formatTime(stepTime)}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
