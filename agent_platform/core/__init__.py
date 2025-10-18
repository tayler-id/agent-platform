"""Core Module for Agent Platform"""
from .tools.base import BaseTool
from .adaptive_learning import (
    AdaptiveLessonOrchestrator,
    AdaptiveLesson,
    TeacherPlannerAgent,
    StudentCompanionAgent,
    FeedbackAggregatorAgent,
    FeedbackSignal,
    LessonConfig,
    LessonObjective,
    StudentProfile,
)

__all__ = [
    "AdaptiveLesson",
    "AdaptiveLessonOrchestrator",
    "BaseTool",
    "FeedbackAggregatorAgent",
    "FeedbackSignal",
    "LessonConfig",
    "LessonObjective",
    "StudentCompanionAgent",
    "StudentProfile",
    "TeacherPlannerAgent",
]

try:  # pragma: no cover - guard for optional heavy dependencies
    from .agent_framework import AgentFramework
    from .models.agent import Agent, AgentConfig, AgentState, AgentStats
except Exception:  # pragma: no cover
    AgentFramework = None  # type: ignore
    Agent = AgentConfig = AgentState = AgentStats = None  # type: ignore
else:
    __all__.extend([
        "AgentFramework",
        "Agent",
        "AgentConfig",
        "AgentState",
        "AgentStats",
    ])
