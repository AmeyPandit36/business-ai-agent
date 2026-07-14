import { useState, useRef, useEffect, useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { Send, BotMessageSquare, LayoutDashboard } from 'lucide-react';

import { useRun } from '../lib/RunContext';
import { AdvisorContextBuilder } from '../lib/advisor/AdvisorContextBuilder';
import { AdvisorPromptBuilder } from '../lib/advisor/AdvisorPromptBuilder';
import { SuggestedQuestionGenerator } from '../lib/advisor/SuggestedQuestionGenerator';

import SuggestedQuestionsPanel from './advisor/SuggestedQuestionsPanel';
import BusinessContextPanel from './advisor/BusinessContextPanel';
import ChatMessageCard from './advisor/ChatMessageCard';

// ─── Types ────────────────────────────────────────────────────────────────────

interface ChatMessage {
  role: 'user' | 'model';
  content: string;
}

const BACKEND_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Staged progress messages for visible thinking indicator
const THINKING_STAGES = [
  'Loading business context…',
  'Analyzing historical runs…',
  'Consulting business memory…',
  'Formulating structured insight…',
];

// ─── Welcome Message ──────────────────────────────────────────────────────────

const WELCOME_MESSAGE: ChatMessage = {
  role: 'model',
  content: `Observation
Welcome. I am your AI Business Advisor. I have access to your latest business run, historical performance data, and analytical reports.

Evidence
I am ready to answer questions using the active run context loaded in the sidebar.

Business Impact
Ask me anything about your business — revenue shifts, inventory risks, customer trends, or operational priorities.

Recommendation
Start by selecting a suggested inquiry on the left, or type your own business question below.

Confidence
Ready to assist. Questions requiring specific run data will be answered with evidence-backed structure.`,
};

// ─── Component ────────────────────────────────────────────────────────────────

export default function AdvisorPage() {
  const { runsList, selectedRun, loading } = useRun();
  const navigate = useNavigate();

  const [messages, setMessages] = useState<ChatMessage[]>([WELCOME_MESSAGE]);
  const [input, setInput] = useState('');
  const [isThinking, setIsThinking] = useState(false);
  const [thinkingStage, setThinkingStage] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const thinkingIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Build context from active run
  const context = useMemo(() => {
    if (!selectedRun) return null;
    return AdvisorContextBuilder.build(selectedRun, runsList);
  }, [selectedRun, runsList]);

  // Build suggested question categories
  const questionCategories = useMemo(() => {
    if (!context) return [];
    return SuggestedQuestionGenerator.generate(context);
  }, [context]);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isThinking]);

  // Cleanup interval on unmount
  useEffect(() => {
    return () => {
      if (thinkingIntervalRef.current) clearInterval(thinkingIntervalRef.current);
    };
  }, []);

  const startThinkingAnimation = () => {
    setThinkingStage(0);
    thinkingIntervalRef.current = setInterval(() => {
      setThinkingStage((s) => (s + 1) % THINKING_STAGES.length);
    }, 1200);
  };

  const stopThinkingAnimation = () => {
    if (thinkingIntervalRef.current) {
      clearInterval(thinkingIntervalRef.current);
      thinkingIntervalRef.current = null;
    }
    setThinkingStage(0);
  };

  const sendMessage = useCallback(
    async (question: string) => {
      if (!question.trim() || isThinking || !selectedRun || !context) return;

      const userMsg: ChatMessage = { role: 'user', content: question.trim() };
      const updatedMessages = [...messages, userMsg];
      setMessages(updatedMessages);
      setInput('');
      setIsThinking(true);
      setError(null);
      startThinkingAnimation();

      try {
        // Build enhanced prompt with context injection
        const enhancedQuestion = AdvisorPromptBuilder.buildPrompt(question, context);

        // Limit history to last 3 turns (6 messages), excluding welcome message
        const historyWithoutWelcome = updatedMessages.slice(1); // remove welcome
        const limitedHistory = AdvisorPromptBuilder.limitHistory(historyWithoutWelcome as any);

        const payload = {
          question: enhancedQuestion,
          history: limitedHistory,
        };

        const resp = await fetch(`${BACKEND_URL}/api/runs/${selectedRun.id}/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });

        if (!resp.ok) {
          throw new Error(`Backend error: ${resp.status} ${resp.statusText}`);
        }

        const data = await resp.json();

        if (!data.success) {
          throw new Error(data.error || 'Unknown server error');
        }

        const modelMsg: ChatMessage = {
          role: 'model',
          content: data.data?.answer || 'I was unable to generate a response.',
        };

        setMessages((prev) => [...prev, modelMsg]);
      } catch (err: any) {
        setError(err.message || 'Failed to reach the advisor. Is the backend running?');
      } finally {
        stopThinkingAnimation();
        setIsThinking(false);
      }
    },
    [messages, isThinking, selectedRun, context]
  );

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage(input);
    }
  };

  // Navigate from quick actions inside chat messages
  const handleActionClick = useCallback(
    (action: string) => {
      switch (action) {
        case 'Open Analytics':
          navigate('/analytics');
          break;
        case 'Open Report':
          navigate('/reports');
          break;
        case 'Compare Runs':
          navigate('/analytics');
          break;
        case 'Open Dashboard':
          navigate('/');
          break;
        case 'View Inventory':
          navigate('/analytics');
          break;
        case 'Run Details':
          if (selectedRun) navigate(`/runs/${selectedRun.id}`);
          break;
      }
    },
    [navigate, selectedRun]
  );

  // ── Loading state ─────────────────────────────────────────────────────────

  if (loading && runsList.length === 0) {
    return (
      <div className="advisor-loading-state">
        <div className="spinner spinner-lg" />
        <p>Loading AI Business Advisor…</p>
      </div>
    );
  }

  // ── Empty state (no runs) ─────────────────────────────────────────────────

  if (!loading && runsList.filter((r) => r.workflow_status === 'success').length === 0) {
    return (
      <div className="advisor-empty-state">
        <div className="advisor-empty-icon">
          <BotMessageSquare size={48} style={{ color: 'var(--text-muted)' }} />
        </div>
        <h2 className="advisor-empty-title">AI Business Advisor requires business data</h2>
        <p className="advisor-empty-hint">
          The advisor needs at least one successfully completed analysis run to provide
          contextual business insights. Upload a daily sales file and trigger the pipeline
          to get started.
        </p>
        <div className="advisor-empty-actions">
          <button
            className="btn btn-primary"
            onClick={() => navigate('/')}
          >
            <LayoutDashboard size={14} />
            Go to Dashboard
          </button>
          <button
            className="btn btn-secondary"
            onClick={() => navigate('/sources')}
          >
            Upload Data &amp; Run Analysis
          </button>
        </div>
      </div>
    );
  }

  // ── Main layout ───────────────────────────────────────────────────────────

  return (
    <div className="advisor-page animate-fade-in">
      {/* ── Left sidebar: Suggested questions ── */}
      <SuggestedQuestionsPanel
        categories={questionCategories}
        onQuestionClick={(q) => sendMessage(q)}
        disabled={isThinking}
      />

      {/* ── Center: Chat workspace ── */}
      <main className="advisor-center">
        {/* Page title row */}
        <div className="advisor-center-header">
          <div>
            <h2>AI Business Advisor</h2>
            <p className="advisor-center-subtitle">
              Consulting on{' '}
              <strong>{selectedRun?.filename ?? 'latest run'}</strong>
            </p>
          </div>
        </div>

        {/* Message list */}
        <div className="advisor-messages-viewport">
          {messages.map((msg, i) => (
            <ChatMessageCard
              key={i}
              message={msg}
              onActionClick={handleActionClick}
            />
          ))}

          {/* Staged thinking indicator */}
          {isThinking && (
            <div className="advisor-chat-row advisor-chat-row--advisor">
              <div className="advisor-avatar advisor-avatar--pulse">
                <BotMessageSquare size={14} style={{ color: 'var(--accent-secondary)' }} />
              </div>
              <div className="advisor-thinking-bubble">
                <div className="advisor-thinking-dots">
                  <span /><span /><span />
                </div>
                <span className="advisor-thinking-label">
                  {THINKING_STAGES[thinkingStage]}
                </span>
              </div>
            </div>
          )}

          {/* Error banner */}
          {error && (
            <div className="advisor-error-banner">
              <strong>Error: </strong>{error}
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input row */}
        <div className="advisor-input-row">
          <textarea
            ref={inputRef}
            className="advisor-input"
            placeholder={
              selectedRun
                ? `Ask about ${selectedRun.filename}…`
                : 'Select a run to begin…'
            }
            value={input}
            rows={1}
            disabled={isThinking || !selectedRun}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
          />
          <button
            className="advisor-send-btn"
            onClick={() => sendMessage(input)}
            disabled={isThinking || !input.trim() || !selectedRun}
            aria-label="Send question"
          >
            <Send size={16} />
          </button>
        </div>
        <div className="advisor-input-hint">
          Press <kbd>Enter</kbd> to send · <kbd>Shift + Enter</kbd> for new line
        </div>
      </main>

      {/* ── Right sidebar: Business context ── */}
      {context && <BusinessContextPanel context={context} />}
    </div>
  );
}
