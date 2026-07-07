"""
backend.agents — Autonomous AI Agents
======================================

This package will contain all agent implementations:
    - DataCleaningAgent
    - DataValidationAgent
    - AnalysisAgent
    - RecommendationAgent
    - ReportAgent
    - OrchestratorAgent

Each agent will follow a common interface defined in a base class.
"""

from backend.agents.base_agent import AgentInput, AgentOutput, BaseAgent
from backend.agents.data_cleaning_agent import DataCleaningAgent
from backend.agents.data_validation_agent import DataValidationAgent
from backend.agents.business_analytics_agent import BusinessAnalyticsAgent
from backend.agents.executive_intelligence_agent import ExecutiveIntelligenceAgent
from backend.agents.critic_agent import CriticAgent
from backend.agents.report_agent import ReportAgent

__all__ = [
    "AgentInput",
    "AgentOutput",
    "BaseAgent",
    "DataCleaningAgent",
    "DataValidationAgent",
    "BusinessAnalyticsAgent",
    "ExecutiveIntelligenceAgent",
    "CriticAgent",
    "ReportAgent",
]

