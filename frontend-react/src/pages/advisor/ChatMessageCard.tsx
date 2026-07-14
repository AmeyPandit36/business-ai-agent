import { Shield, Sparkles, BarChart2, FileText, ArrowRight, PlayCircle, Eye, RefreshCcw } from 'lucide-react';
import { AdvisorResponseParser } from '../../lib/advisor/AdvisorResponseParser';

interface ChatMessage {
  role: 'user' | 'model';
  content: string;
}

interface ChatMessageCardProps {
  message: ChatMessage;
  onActionClick: (action: string) => void;
}

export default function ChatMessageCard({ message, onActionClick }: ChatMessageCardProps) {
  const isUser = message.role === 'user';

  if (isUser) {
    return (
      <div className="advisor-chat-row advisor-chat-row--user">
        <div className="advisor-bubble advisor-bubble--user">{message.content}</div>
      </div>
    );
  }

  // Parse AI response using AdvisorResponseParser
  const parsed = AdvisorResponseParser.parse(message.content);

  const renderConfidenceColor = (score: number) => {
    if (score >= 85) return 'var(--success)';
    if (score >= 70) return 'var(--warning)';
    return 'var(--danger)';
  };

  const getActionIcon = (action: string) => {
    switch (action) {
      case 'Open Analytics':
        return <BarChart2 size={12} />;
      case 'Open Report':
        return <FileText size={12} />;
      case 'Compare Runs':
        return <RefreshCcw size={12} />;
      case 'View Inventory':
        return <Eye size={12} />;
      case 'Run Details':
        return <PlayCircle size={12} />;
      default:
        return <ArrowRight size={12} />;
    }
  };

  const handleSourceClick = (source: string) => {
    switch (source) {
      case 'Analytics':
        onActionClick('Open Analytics');
        break;
      case 'Latest Run':
      case 'Critic Report':
      case 'Validation Report':
        onActionClick('Run Details');
        break;
      case 'Executive Report':
        onActionClick('Open Report');
        break;
      case 'Business Memory':
        onActionClick('Compare Runs');
        break;
    }
  };

  return (
    <div className="advisor-chat-row advisor-chat-row--advisor">
      <div className="advisor-avatar">
        <Sparkles size={14} style={{ color: 'var(--accent-secondary)' }} />
      </div>
      <div className="advisor-message-container">
        {/* Structured Sections */}
        <div className="advisor-parsed-card">
          {/* Observation Section */}
          {parsed.observation && (
            <div className="advisor-parsed-section">
              <div className="advisor-section-header">
                <span className="advisor-section-icon">📊</span>
                <span>Observation</span>
              </div>
              <p className="advisor-section-body">{parsed.observation}</p>
            </div>
          )}

          {/* Evidence Section */}
          {parsed.evidence && (
            <div className="advisor-parsed-section">
              <div className="advisor-section-header">
                <span className="advisor-section-icon">🔍</span>
                <span>Evidence</span>
              </div>
              <p className="advisor-section-body">{parsed.evidence}</p>
            </div>
          )}

          {/* Business Impact Section */}
          {parsed.businessImpact && (
            <div className="advisor-parsed-section">
              <div className="advisor-section-header">
                <span className="advisor-section-icon">💼</span>
                <span>Business Impact</span>
              </div>
              <p className="advisor-section-body">{parsed.businessImpact}</p>
            </div>
          )}

          {/* Recommendation Section */}
          {parsed.recommendation && (
            <div className="advisor-parsed-section advisor-parsed-section--rec">
              <div className="advisor-section-header">
                <span className="advisor-section-icon">✅</span>
                <span style={{ fontWeight: 700, color: 'var(--accent-secondary)' }}>
                  Recommended Action
                </span>
              </div>
              <p className="advisor-section-body">{parsed.recommendation}</p>
            </div>
          )}

          {/* Confidence Section */}
          {parsed.confidence && (
            <div className="advisor-parsed-section advisor-parsed-section--conf">
              <div className="advisor-section-header">
                <span className="advisor-section-icon">🎯</span>
                <span>Confidence Assessment</span>
                <span
                  className="confidence-badge"
                  style={{
                    backgroundColor: renderConfidenceColor(parsed.confidenceScore) + '1a',
                    color: renderConfidenceColor(parsed.confidenceScore),
                    border: `1px solid ${renderConfidenceColor(parsed.confidenceScore)}33`,
                  }}
                >
                  {parsed.confidenceScore}%
                </span>
              </div>
              <p className="advisor-section-body" style={{ fontStyle: 'italic' }}>
                {parsed.confidence}
              </p>
            </div>
          )}
        </div>

        {/* References Strip */}
        {parsed.sources.length > 0 && (
          <div className="advisor-references-strip">
            <span className="advisor-references-label">References:</span>
            <div className="advisor-references-list">
              {parsed.sources.map((src) => (
                <button
                  key={src}
                  className="advisor-reference-badge"
                  onClick={() => handleSourceClick(src)}
                  title={`Click to open context details for ${src}`}
                >
                  <Shield size={10} />
                  <span>{src}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Quick Actions Strip */}
        {parsed.quickActions.length > 0 && (
          <div className="advisor-actions-strip">
            {parsed.quickActions.map((act) => (
              <button
                key={act}
                className="advisor-action-btn"
                onClick={() => onActionClick(act)}
              >
                {getActionIcon(act)}
                <span>{act}</span>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
