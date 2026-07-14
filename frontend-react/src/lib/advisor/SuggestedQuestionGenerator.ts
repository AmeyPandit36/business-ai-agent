import type { AdvisorContextData } from './AdvisorContextBuilder';

export interface SuggestedQuestionCategory {
  categoryName: string;
  questions: string[];
}

export class SuggestedQuestionGenerator {
  static generate(context: AdvisorContextData): SuggestedQuestionCategory[] {
    const categories: SuggestedQuestionCategory[] = [];

    // Category 1: Financial Performance
    const financialQuestions = [
      'Compare this run with the previous period.',
      'What should I focus on today to drive sales?',
    ];
    if (context.kpis.revenue === 0) {
      financialQuestions.unshift('Why is our recorded revenue zero?');
    } else {
      financialQuestions.unshift('Why did revenue change?');
    }
    categories.push({
      categoryName: '📈 Financial Performance',
      questions: financialQuestions,
    });

    // Category 2: Inventory & Operations
    const inventoryQuestions = [
      'Which products should I restock first?',
      'What inventory requires immediate attention?',
    ];
    categories.push({
      categoryName: '📦 Inventory & Operations',
      questions: inventoryQuestions,
    });

    // Category 3: Data Quality & Risk
    const riskQuestions = ['Show my biggest business risks.'];
    if (context.activeRun.business_health_score !== null && context.activeRun.business_health_score < 75) {
      riskQuestions.unshift('What is hurting my Business Health?');
    } else {
      riskQuestions.unshift('How can we further improve Business Health?');
    }
    if (context.alerts.length > 0) {
      riskQuestions.push('What data quality anomalies require attention?');
    }
    categories.push({
      categoryName: '⚠️ Risk & Integrity',
      questions: riskQuestions,
    });

    // Category 4: Strategic Planning
    const strategicQuestions = [
      "Give me today's top three strategic actions.",
      'Summarize the last 5 business runs.',
      'Which customers are becoming inactive?',
    ];
    categories.push({
      categoryName: '🎯 Strategic Analysis',
      questions: strategicQuestions,
    });

    return categories;
  }
}
