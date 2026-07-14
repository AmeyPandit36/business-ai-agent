import type { AdvisorContextData } from './AdvisorContextBuilder';

export interface ChatMessage {
  role: 'user' | 'model';
  content: string;
}

export class AdvisorPromptBuilder {
  /**
   * Build the structured prompt containing instructions, user question, business context, and memory.
   */
  static buildPrompt(question: string, context: AdvisorContextData): string {
    return `
User Question: "${question}"

=== INSTRUCTIONS ===
You are an experienced Business Analyst. Reason over the provided reports and historical context to answer the user's question.
If the provided report details do NOT contain sufficient evidence to answer the question, state exactly: "I cannot find sufficient evidence in your current reports to answer this question. Please upload additional transactional history." Do NOT make assumptions or default to placeholder numbers.

You MUST format your answer EXACTLY using the section headers on separate lines, with NO asterisks, hashtags, or formatting on the headers:

Observation
[A 1-sentence description of the key observation]

Evidence
[A 1-sentence statement of the specific data, values, or trends used. Explain here what reports or memory records you referenced]

Business Impact
[A 1-2 sentence description of the financial or operational consequence of this observation]

Recommendation
[A 1-sentence concrete, direct, and actionable recommendation]

Confidence
[A confidence percentage based on data completeness, e.g. 95%, followed by a 1-sentence explanation of what evidence was used and how complete it is]

=== ACTIVE RUN CONTEXT ===
- File: ${context.activeRun.filename}
- Date: ${context.activeRun.date}
- Business Health: ${context.activeRun.business_health_score !== null ? `${context.activeRun.business_health_score}/100` : 'Not computed'}
- Quality Score: ${context.activeRun.quality_score !== null ? `${context.activeRun.quality_score}%` : 'Not computed'}
- KPIs:
  * Revenue: ₹${context.kpis.revenue.toLocaleString('en-IN')}
  * Gross Profit: ₹${context.kpis.profit.toLocaleString('en-IN')} (Margin: ${context.kpis.profitMarginPct}%)
  * Orders: ${context.kpis.orders.toLocaleString('en-IN')}
  * Customers: ${context.kpis.customers.toLocaleString('en-IN')}
  * Avg Order Value: ₹${context.kpis.avgOrderValue.toLocaleString('en-IN')}

=== COMPARISON CONTEXT ===
${context.comparisonRunText}

=== BUSINESS MEMORY (LAST 5 SUCCESSFUL RUNS) ===
${context.historicalRunsText}
`;
  }

  /**
   * Limit the conversational history to the last 3 turns (max 6 messages).
   */
  static limitHistory(history: ChatMessage[]): Array<{ role: string; content: string }> {
    // Each turn consists of 1 user message and 1 model response. Last 3 turns = last 6 messages.
    const limited = history.slice(-6);
    return limited.map((m) => ({
      role: m.role,
      content: m.content,
    }));
  }
}
