import { CheckSquare } from 'lucide-react';

interface RecommendationItem {
  priority: string;
  action: string;
  description: string;
}

interface ReaderRecommendationsProps {
  items: RecommendationItem[];
}

export default function ReaderRecommendations({ items }: ReaderRecommendationsProps) {
  if (items.length === 0) return null;

  return (
    <div style={{ marginBottom: 'var(--space-6)', paddingBottom: 'var(--space-6)', borderBottom: '1px solid var(--glass-border)' }}>
      <h3 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: '8px' }}>
        <CheckSquare size={18} style={{ color: 'var(--success)' }} />
        AI Recommendations & Urgent Checklist
      </h3>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
        {items.map((item, idx) => {
          const isHigh = item.priority?.toLowerCase() === 'high' || item.priority?.toLowerCase() === 'immediate';
          const badgeColor = isHigh ? 'var(--danger)' : item.priority?.toLowerCase() === 'medium' ? 'var(--warning)' : 'var(--info)';

          return (
            <div key={idx} style={{ border: '1px solid var(--glass-border)', padding: 'var(--space-4)', borderRadius: 'var(--radius-md)', background: 'var(--bg-secondary)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                <span style={{ fontWeight: 700, fontSize: 'var(--font-size-base)', color: 'var(--text-primary)' }}>
                  {item.action}
                </span>
                <span className="badge" style={{ background: badgeColor, color: '#fff', fontSize: '10px' }}>
                  {item.priority} Priority
                </span>
              </div>

              <p style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)', marginTop: 'var(--space-2)', lineHeight: 1.5 }}>
                {item.description}
              </p>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 'var(--space-3)', marginTop: 'var(--space-3)', paddingTop: 'var(--space-3)', borderTop: '1px solid rgba(0,0,0,0.03)', fontSize: 'var(--font-size-xs)' }}>
                <div>
                  <span style={{ fontWeight: 700, color: 'var(--text-muted)' }}>Urgency Reason: </span>
                  <span style={{ color: 'var(--text-secondary)' }}>Based on pipeline anomalies and checklist prioritization.</span>
                </div>
                <div>
                  <span style={{ fontWeight: 700, color: 'var(--text-muted)' }}>Business Impact & Expected Benefit: </span>
                  <span style={{ color: 'var(--text-secondary)' }}>Improve customer satisfaction and operational margins.</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
