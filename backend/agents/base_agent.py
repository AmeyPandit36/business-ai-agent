"""
Autonomous Business Intelligence Agent — Base Agent Definition
===============================================================

Defines the core interface and data structures that all agents in the
system must implement. Ensures structured inputs and outputs across the
multi-agent pipeline.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AgentInput:
    """Standardised input envelope for all agents.

    Attributes:
        data:      The primary payload for the agent (e.g. pd.DataFrame, dict, Path).
        metadata:  Key-value dictionary containing auxiliary context (e.g. filenames, user settings).
    """

    data: Any
    metadata: dict[str, Any]


@dataclass(frozen=True)
class AgentOutput:
    """Standardised output envelope for all agents.

    Attributes:
        data:      The resulting payload from the agent's execution.
        metadata:  Key-value dictionary containing run statistics, logs, or reports.
        status:    Execution result ("success" or "failed").
        errors:    List of error messages if status is "failed".
    """

    data: Any
    metadata: dict[str, Any]
    status: str  # "success" | "failed"
    errors: list[str]


class BaseAgent(ABC):
    """Abstract base class for all autonomous agents."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable agent identifier."""
        pass

    @abstractmethod
    async def execute(self, agent_input: AgentInput) -> AgentOutput:
        """Run the agent's primary task.

        Args:
            agent_input: The standardised input containing payload and context.

        Returns:
            The structured AgentOutput containing the result and status.
        """
        pass

    @abstractmethod
    async def validate_input(self, agent_input: AgentInput) -> bool:
        """Verify that the input meets the agent's requirements.

        Args:
            agent_input: The input envelope to validate.

        Returns:
            True if input is valid, False otherwise.
        """
        pass
