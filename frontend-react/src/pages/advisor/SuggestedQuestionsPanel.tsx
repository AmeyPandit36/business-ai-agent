import type { SuggestedQuestionCategory } from '../../lib/advisor/SuggestedQuestionGenerator';

interface SuggestedQuestionsPanelProps {
  categories: SuggestedQuestionCategory[];
  onQuestionClick: (q: string) => void;
  disabled?: boolean;
}

export default function SuggestedQuestionsPanel({
  categories,
  onQuestionClick,
  disabled = false,
}: SuggestedQuestionsPanelProps) {
  return (
    <aside className="advisor-left-sidebar">
      <div className="advisor-sidebar-title">Suggested Inquiries</div>
      <p className="advisor-sidebar-subtitle">
        Click a structured prompt to query the advisor about this run:
      </p>

      <div className="advisor-suggested-groups">
        {categories.map((cat) => (
          <div key={cat.categoryName} className="advisor-suggested-group">
            <div className="advisor-suggested-group-title">{cat.categoryName}</div>
            <div className="advisor-suggested-list">
              {cat.questions.map((q) => (
                <button
                  key={q}
                  className="advisor-suggested-btn"
                  onClick={() => onQuestionClick(q)}
                  disabled={disabled}
                  title={q}
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
    </aside>
  );
}
