import { Award } from 'lucide-react';

interface HealthFactor {
  item: string;
  explanation: string;
  points: number;
}

interface ReaderHealthBreakdownProps {
  score: number;
  factors: HealthFactor[];
}

export default function ReaderHealthBreakdown({ score, factors }: ReaderHealthBreakdownProps) {
  return (
    <div style={{ marginBottom: 'var(--space-6)', paddingBottom: 'var(--space-6)', borderBottom: '1px solid var(--glass-border)' }}>
      <h3 style={{ fontSize: 'var(--font-size-lg)', fontWeight: 800, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: '8px' }}>
        <Award size={18} style={{ color: 'var(--accent-primary)' }} />
        Business Health Score ({score}/100)
      </h3>

      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>Evaluation Factor</th>
              <th>AI Diagnostic Observation</th>
              <th style={{ textAlign: 'right' }}>Score Impact</th>
            </tr>
          </thead>
          <tbody>
            {factors.map((factor, idx) => (
              <tr key={idx}>
                <td style={{ fontWeight: 600 }}>{factor.item}</td>
                <td>{factor.explanation}</td>
                <td style={{
                  textAlign: 'right',
                  fontWeight: 700,
                  color: factor.points >= 0 ? 'var(--success)' : 'var(--danger)'
                }}>
                  {factor.points >= 0 ? `+${factor.points}` : factor.points}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
