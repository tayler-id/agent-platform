"""Agent Platform Package."""

__all__ = []

try:  # pragma: no cover - optional dependency guard for lightweight environments
    from .core.agent_framework import AgentFramework  # type: ignore
except (ModuleNotFoundError, Exception):  # pragma: no cover
    AgentFramework = None  # type: ignore
else:
    __all__.append("AgentFramework")
