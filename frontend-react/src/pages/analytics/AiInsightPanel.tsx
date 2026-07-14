import { useState } from 'react';
import { Sparkles, ChevronDown, ChevronUp } from 'lucide-react';

interface AiInsightPanelProps {
  /** Multi-line string with sections separated by \n\n.
   *  Expected format produced by useAnalyticsData:
   *  "📊 Observation: ..."
   *  "🔍 Why: ..."
   *  "💼 Business Impact: ..."
   *  "✅ Recommendation: ..."
   */
  insight: string;
  defaultOpen?: boolean;
}

const SECTION_ICONS: Record<string, string> = {
  'Observation': '📊',
  'Why': '🔍',
  'Business Impact': '💼',
  'Recommendation': '✅',
};

interface Section {
  title: string;
  icon: string;
  body: string;
}

function parseInsight(text: string): Section[] {
  return text
    .split('\n\n')
    .map((block) => block.trim())
    .filter(Boolean)
    .map((block) => {
      // Try to match "ICON Title: body"
      const match = block.match(/^([\p{Emoji}]\s*)?([^:]+):\s*([\s\S]+)$/u);
      if (match) {
        const rawTitle = match[2].trim();
        const body = match[3].trim();
        const icon = SECTION_ICONS[rawTitle] ?? match[1]?.trim() ?? '•';
        return { title: rawTitle, icon, body };
      }
      return { title: 'Note', icon: '•', body: block };
    });
}

export default function AiInsightPanel({ insight, defaultOpen = false }: AiInsightPanelProps) {
  const [open, setOpen] = useState(defaultOpen);
  const sections = parseInsight(insight);

  return (
    <div className="ai-insight-panel">
      <button
        className="ai-insight-toggle"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
      >
        <Sparkles size={13} style={{ color: 'var(--accent-primary)' }} />
        <span>AI Insight</span>
        {open ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
      </button>

      {open && (
        <div className="ai-insight-body">
          {sections.map((s, i) => (
            <div key={i} className="ai-insight-section">
              <div className="ai-insight-section-title">
                <span>{s.icon}</span>
                <strong>{s.title}</strong>
              </div>
              <p className="ai-insight-section-body">{s.body}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
