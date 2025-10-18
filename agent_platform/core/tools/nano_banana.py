"""Synthetic Nano Banana API integration for adaptive lesson generation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional
import re
import uuid

from .base import BaseTool, ToolConfig


@dataclass
class NanoBananaActivity:
    title: str
    modality: str
    instructions: str
    difficulty: str
    focus_skills: List[str]
    formative_check: str


class NanoBananaTool(BaseTool):
    """Lightweight content generator that emulates the Nano Banana API."""

    def __init__(self) -> None:
        super().__init__(ToolConfig(name="nano_banana", version="1.0.0"))
        # Allow the framework to treat the tool itself as the callable instance
        self.tool_instance = self

    def execute(
        self,
        prompt: str,
        *,
        difficulty: str = "on_level",
        focus_skills: Optional[Iterable[str]] = None,
        activity_count: int = 3,
        modalities: Optional[Iterable[str]] = None,
    ) -> Dict[str, Any]:
        """Generate structured lesson text based on the supplied prompt."""

        focus_list = [skill for skill in (focus_skills or []) if skill]
        if not focus_list:
            focus_list = ["core understanding"]

        tiers = ["support", "on_level", "extension"]
        difficulty = difficulty or "on_level"
        requested_modalities = list(modalities) if modalities else []
        if not requested_modalities:
            requested_modalities = ["discussion", "hands_on", "reflection"]

        activities = []
        for index in range(activity_count):
            tier = tiers[index % len(tiers)]
            modality = requested_modalities[index % len(requested_modalities)]
            activities.append(
                NanoBananaActivity(
                    title=f"{prompt} activity {index + 1} ({tier})",
                    modality=modality,
                    instructions=self._build_instructions(prompt, tier, modality, focus_list),
                    difficulty=tier if tier != "on_level" else difficulty,
                    focus_skills=focus_list,
                    formative_check=self._build_formative_check(prompt, focus_list, tier),
                )
            )

        return {
            "prompt": prompt,
            "difficulty": difficulty,
            "focus_skills": focus_list,
            "overview": self._build_overview(prompt, focus_list, difficulty),
            "activities": [activity.__dict__ for activity in activities],
            "assessments": self._build_assessments(prompt, focus_list),
        }

    # Alias used by smolagents
    run = BaseTool.run

    def _build_overview(self, prompt: str, focus_list: List[str], difficulty: str) -> str:
        focus_text = ", ".join(focus_list)
        return (
            f"Guide learners through {prompt} with an emphasis on {focus_text}. "
            f"The base difficulty is {difficulty.replace('_', ' ')} and includes quick formative moments."
        )

    def _build_instructions(
        self,
        prompt: str,
        tier: str,
        modality: str,
        focus_list: List[str],
    ) -> str:
        focus_text = ", ".join(focus_list)
        tier_text = tier.replace("_", " ")
        return (
            f"Facilitate a {modality.replace('_', ' ')} experience about {prompt}. "
            f"Offer {tier_text} scaffolds and highlight {focus_text}. Invite students to explain the concept back to you."
        )

    def _build_formative_check(self, prompt: str, focus_list: List[str], tier: str) -> str:
        focus_text = ", ".join(focus_list)
        if tier == "extension":
            return f"Ask learners to design a new example of {prompt} that also demonstrates {focus_text}."
        if tier == "support":
            return f"Have learners restate the steps of {prompt} in their own words while pointing to {focus_text}."
        return f"Quick thumbs-up check after modelling {prompt}, then cold-call for a summary highlighting {focus_text}."

    def _build_assessments(self, prompt: str, focus_list: List[str]) -> List[Dict[str, str]]:
        focus_text = ", ".join(focus_list)
        return [
            {
                "type": "exit_ticket",
                "prompt": f"Explain {prompt} and connect it to {focus_text} in two sentences.",
            },
            {
                "type": "reflection",
                "prompt": f"What helped you understand {prompt}? List one strategy to reuse tomorrow.",
            },
        ]

    def generate_asset_metadata(
        self,
        description: str,
        media_type: str,
        *,
        theme: Optional[str] = None,
        accessibility: Optional[Iterable[str]] = None,
    ) -> Dict[str, Any]:
        slug = re.sub(r"[^a-z0-9]+", "-", description.lower()).strip("-")
        asset_id = f"nb-{media_type}-{uuid.uuid4().hex[:8]}"
        accessibility_tags = [tag for tag in (accessibility or []) if tag]
        if theme:
            accessibility_tags.append(f"theme:{theme}")
        return {
            "asset_id": asset_id,
            "description": description,
            "media_type": media_type,
            "slug": slug,
            "accessibility_tags": accessibility_tags,
        }


__all__ = ["NanoBananaTool", "NanoBananaActivity"]
