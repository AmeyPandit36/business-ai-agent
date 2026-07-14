export interface ParsedAdvisorResponse {
  rawText: string;
  observation: string;
  evidence: string;
  businessImpact: string;
  recommendation: string;
  confidence: string;
  confidenceScore: number; // Parsed numeric value (e.g. 92)
  sources: string[];
  quickActions: string[];
}

export class AdvisorResponseParser {
  static parse(text: string): ParsedAdvisorResponse {
    const response: ParsedAdvisorResponse = {
      rawText: text,
      observation: '',
      evidence: '',
      businessImpact: '',
      recommendation: '',
      confidence: '',
      confidenceScore: 100,
      sources: [],
      quickActions: [],
    };

    // Clean text and parse sections
    // Headers to search for (case-insensitive and lax layout)
    const headers = [
      { key: 'observation', patterns: [/Observation\b/i] },
      { key: 'evidence', patterns: [/Evidence\b/i] },
      { key: 'businessImpact', patterns: [/Business\s*Impact\b/i] },
      { key: 'recommendation', patterns: [/Recommendation\b/, /Recommended\s*Action\b/i] },
      { key: 'confidence', patterns: [/Confidence\b/i] },
    ];

    // Split text by lines to extract sections
    const lines = text.split('\n');
    let currentKey: keyof ParsedAdvisorResponse | null = null;
    const accumulator: Record<string, string[]> = {
      observation: [],
      evidence: [],
      businessImpact: [],
      recommendation: [],
      confidence: [],
    };

    for (let line of lines) {
      const trimmed = line.trim();
      if (!trimmed) continue;

      // Check if this line is a header
      let foundHeader = false;
      for (const h of headers) {
        for (const pattern of h.patterns) {
          if (pattern.test(trimmed) && trimmed.length < 25) {
            currentKey = h.key as keyof ParsedAdvisorResponse;
            foundHeader = true;
            break;
          }
        }
        if (foundHeader) break;
      }

      if (foundHeader) continue;

      // Accumulate content if in a section
      if (currentKey && accumulator[currentKey]) {
        accumulator[currentKey].push(trimmed);
      }
    }

    // Assign sections
    response.observation = accumulator.observation.join(' ').trim();
    response.evidence = accumulator.evidence.join(' ').trim();
    response.businessImpact = accumulator.businessImpact.join(' ').trim();
    response.recommendation = accumulator.recommendation.join(' ').trim();
    response.confidence = accumulator.confidence.join(' ').trim();

    // Fallback if formatting was not followed at all
    if (!response.observation) {
      response.observation = text;
    }

    // Parse Confidence score percentage
    const confMatch = response.confidence.match(/(\d+)%/);
    if (confMatch) {
      response.confidenceScore = parseInt(confMatch[1], 10);
    } else {
      // Look at raw text for percentage if confidence section is blank
      const rawMatch = text.match(/Confidence:\s*(\d+)%/i);
      if (rawMatch) {
        response.confidenceScore = parseInt(rawMatch[1], 10);
      }
    }

    // Determine sources used
    const lowerText = text.toLowerCase();
    const sourceKeywords = [
      { name: 'Latest Run', keywords: ['latest run', 'yesterday', 'current run'] },
      { name: 'Business Memory', keywords: ['historical', 'last 5', 'business memory', 'run history'] },
      { name: 'Analytics', keywords: ['analytics', 'trend chart', 'charts'] },
      { name: 'Executive Report', keywords: ['executive report', 'snapshot', 'advisory summary'] },
      { name: 'Validation Report', keywords: ['validation', 'warning', 'errors', 'pipeline check'] },
      { name: 'Critic Report', keywords: ['critic', 'approved', 'approval'] },
    ];

    sourceKeywords.forEach((s) => {
      if (s.keywords.some((k) => lowerText.includes(k))) {
        response.sources.push(s.name);
      }
    });

    // Default source if none matched
    if (response.sources.length === 0) {
      response.sources.push('Latest Run');
    }

    // Dynamic Quick Actions
    if (lowerText.includes('revenue') || lowerText.includes('sales') || lowerText.includes('profit')) {
      response.quickActions.push('Open Analytics', 'Compare Runs');
    }
    if (lowerText.includes('inventory') || lowerText.includes('restock') || lowerText.includes('stock')) {
      response.quickActions.push('View Inventory');
    }
    if (lowerText.includes('report') || lowerText.includes('executive')) {
      response.quickActions.push('Open Report');
    }
    if (lowerText.includes('run') || lowerText.includes('pipeline') || lowerText.includes('audit')) {
      response.quickActions.push('Run Details');
    }
    
    // Always add Open Dashboard as fallback/general
    if (response.quickActions.length === 0) {
      response.quickActions.push('Open Dashboard');
    }

    return response;
  }
}
