"""Adaptive learning orchestration components for differentiated lessons."""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Tuple
from uuid import uuid4

from .tools.nano_banana import NanoBananaTool
from .tools.veo3 import Veo3Tool


@dataclass
class LessonObjective:
    """A learning target the teacher wants to address."""

    id: str
    description: str
    focus_skills: List[str] = field(default_factory=list)
    requires_visuals: bool = False
    difficulty: str = "on_level"


@dataclass
class LessonConfig:
    """Configuration details captured from a teacher."""

    topic: str
    grade_level: str
    duration_minutes: int
    standards: List[str]
    objectives: List[LessonObjective]
    teacher_notes: str = ""
    theme: Optional[str] = None


@dataclass
class LessonAsset:
    asset_id: str
    media_type: str
    description: str
    url: str
    thumbnail_url: str
    alt_text: str
    accessibility_tags: List[str] = field(default_factory=list)


@dataclass
class LessonSegment:
    segment_id: str
    objective_id: str
    title: str
    modality: str
    difficulty_tier: str
    instructions: str
    focus_skills: List[str]
    formative_check: str
    media_assets: List[LessonAsset] = field(default_factory=list)
    supports: List[str] = field(default_factory=list)


@dataclass
class LessonBundle:
    config: LessonConfig
    overview: str
    segments: List[LessonSegment]
    assessments: List[Dict[str, str]]


@dataclass
class StudentProfile:
    student_id: str
    name: str
    reading_level: str
    language: str
    accessibility_needs: List[str] = field(default_factory=list)
    preferred_modalities: List[str] = field(default_factory=list)
    pace_multiplier: float = 1.0
    interests: List[str] = field(default_factory=list)
    support_needs: List[str] = field(default_factory=list)


@dataclass
class StudentSessionSegment:
    segment_id: str
    title: str
    objective_id: str
    modality: str
    difficulty: str
    instructions: str
    focus_skills: List[str]
    supports: List[str]
    media_assets: List[LessonAsset]
    formative_check: str
    notes: List[str] = field(default_factory=list)


@dataclass
class StudentSessionPlan:
    student_id: str
    segments: List[StudentSessionSegment]
    modality_mix: Dict[str, float]
    reflection_prompt: str
    pace_multiplier: float


@dataclass
class FeedbackSignal:
    student_id: str
    segment_id: str
    objective_id: str
    signal_type: str
    value: float
    notes: str = ""


@dataclass
class FeedbackSummary:
    student_actions: Dict[str, List[Dict[str, str]]]
    objective_alerts: Dict[str, Dict[str, float]]
    cohort_notes: List[str]


@dataclass
class AdaptiveLesson:
    bundle: LessonBundle
    student_plans: Dict[str, StudentSessionPlan]


class TeacherPlannerAgent:
    """Produces baseline lesson bundles using Nano Banana and Veo 3."""

    def __init__(self, nano_banana: NanoBananaTool, veo_3: Veo3Tool) -> None:
        self.nano_banana = nano_banana
        self.veo_3 = veo_3

    def generate_lesson_bundle(self, config: LessonConfig) -> LessonBundle:
        segments: List[LessonSegment] = []
        assessments: List[Dict[str, str]] = []
        overview_sections: List[str] = []

        for objective in config.objectives:
            payload = self.nano_banana.execute(
                prompt=objective.description,
                difficulty=objective.difficulty,
                focus_skills=objective.focus_skills,
            )
            overview_sections.append(payload["overview"])
            assessments.extend(
                [
                    {
                        **assessment,
                        "objective_id": objective.id,
                    }
                    for assessment in payload["assessments"]
                ]
            )

            for index, activity in enumerate(payload["activities"]):
                media_assets = []
                if objective.requires_visuals and index == 0:
                    media_assets.append(
                        self._build_visual_asset(
                            config,
                            objective,
                            media_type="video" if "hands_on" in activity["modality"] else "image",
                        )
                    )

                segments.append(
                    LessonSegment(
                        segment_id=f"{objective.id}-seg-{index}",
                        objective_id=objective.id,
                        title=activity["title"],
                        modality=activity["modality"],
                        difficulty_tier=activity["difficulty"],
                        instructions=activity["instructions"],
                        focus_skills=activity["focus_skills"],
                        formative_check=activity["formative_check"],
                        media_assets=media_assets,
                        supports=self._default_supports(activity["difficulty"]),
                    )
                )

        overview = " ".join(overview_sections)
        return LessonBundle(
            config=config,
            overview=overview,
            segments=segments,
            assessments=assessments,
        )

    def _build_visual_asset(
        self,
        config: LessonConfig,
        objective: LessonObjective,
        *,
        media_type: str,
    ) -> LessonAsset:
        payload = self.veo_3.execute(
            description=f"{config.topic}: {objective.description}",
            media_type=media_type,
            theme=config.theme,
        )
        return LessonAsset(
            asset_id=payload["asset_id"],
            media_type=payload["media_type"],
            description=payload["description"],
            url=payload["url"],
            thumbnail_url=payload["thumbnail_url"],
            alt_text=payload["alt_text"],
            accessibility_tags=list(payload.get("accessibility_tags", [])),
        )

    def _default_supports(self, difficulty: str) -> List[str]:
        if difficulty == "support":
            return ["sentence_starters", "guided_practice"]
        if difficulty == "extension":
            return ["open_ended_project", "student_choice"]
        return ["think_pair_share"]


class StudentCompanionAgent:
    """Adapts the teacher bundle to a student's needs and feedback."""

    def __init__(self, profile: StudentProfile, nano_banana: NanoBananaTool, veo_3: Veo3Tool) -> None:
        self.profile = profile
        self.nano_banana = nano_banana
        self.veo_3 = veo_3
        self._current_bundle: Optional[LessonBundle] = None

    def create_session_plan(self, bundle: LessonBundle) -> StudentSessionPlan:
        self._current_bundle = bundle
        segments: List[StudentSessionSegment] = []
        modality_counts: Counter = Counter()

        for segment in bundle.segments:
            personalized = self._personalize_segment(segment)
            segments.append(personalized)
            modality_counts[personalized.modality] += 1

        modality_mix = self._calculate_modality_mix(modality_counts, len(segments))
        reflection_prompt = (
            f"Which activity helped you most with {bundle.config.topic}? "
            "Share one idea to try next time."
        )
        pace = max(0.5, min(2.0, self.profile.pace_multiplier))
        return StudentSessionPlan(
            student_id=self.profile.student_id,
            segments=segments,
            modality_mix=modality_mix,
            reflection_prompt=reflection_prompt,
            pace_multiplier=pace,
        )

    def apply_adjustments(
        self,
        plan: StudentSessionPlan,
        adjustments: Iterable[Dict[str, str]],
    ) -> StudentSessionPlan:
        segments_map: Dict[str, StudentSessionSegment] = {
            segment.segment_id: deepcopy(segment) for segment in plan.segments
        }
        order = [segment.segment_id for segment in plan.segments]
        appended_segments: List[StudentSessionSegment] = []
        pace = plan.pace_multiplier

        for action in adjustments:
            action_type = action.get("type")
            if action_type == "reteach":
                segment_id = action.get("segment_id")
                if segment_id and segment_id in segments_map:
                    segments_map[segment_id] = self._reteach_segment(
                        segments_map[segment_id],
                        modality_override=action.get("modality"),
                        support_hint=action.get("support"),
                    )
            elif action_type == "pace_adjustment":
                pace = self._adjust_pace(pace, action.get("pace"))
            elif action_type == "extension":
                appended_segments.append(self._build_extension_segment(action))
            elif action_type == "modality_shift":
                segment_id = action.get("segment_id")
                if segment_id and segment_id in segments_map:
                    segment = segments_map[segment_id]
                    new_modality = action.get("modality", segment.modality)
                    if new_modality != segment.modality:
                        segment.modality = new_modality
                        segment.notes.append("Shifted modality after cohort signal.")
                        segment.media_assets = self._ensure_media(segment.media_assets, new_modality)

        ordered_segments = [segments_map[segment_id] for segment_id in order]
        ordered_segments.extend(appended_segments)
        modality_counts = Counter(segment.modality for segment in ordered_segments)
        modality_mix = self._calculate_modality_mix(modality_counts, len(ordered_segments))

        return StudentSessionPlan(
            student_id=plan.student_id,
            segments=ordered_segments,
            modality_mix=modality_mix,
            reflection_prompt=plan.reflection_prompt,
            pace_multiplier=pace,
        )

    def _personalize_segment(self, segment: LessonSegment) -> StudentSessionSegment:
        target_modality = self._select_modality(segment.modality)
        supports = list(segment.supports)
        notes: List[str] = []
        instructions = segment.instructions

        if self.profile.reading_level == "below":
            supports.append("vocabulary_preview")
            instructions += " Provide key vocabulary with visuals before students attempt the task."
            notes.append("Added supports for below-grade reading level.")
        elif self.profile.reading_level == "above":
            supports.append("challenge_prompt")
            notes.append("Added challenge prompt for accelerated learner.")

        if "read_aloud" in self.profile.accessibility_needs:
            supports.append("read_aloud_enabled")
        if "movement" in self.profile.support_needs:
            supports.append("incorporate_movement")

        media_assets = self._ensure_media(segment.media_assets, target_modality)

        return StudentSessionSegment(
            segment_id=segment.segment_id,
            title=segment.title,
            objective_id=segment.objective_id,
            modality=target_modality,
            difficulty=segment.difficulty_tier,
            instructions=instructions,
            focus_skills=segment.focus_skills,
            supports=supports,
            media_assets=media_assets,
            formative_check=segment.formative_check,
            notes=notes,
        )

    def _select_modality(self, base_modality: str) -> str:
        if self.profile.preferred_modalities:
            primary = self.profile.preferred_modalities[0]
            if primary:
                return primary
        return base_modality

    def _calculate_modality_mix(self, counts: Counter, total: int) -> Dict[str, float]:
        if total == 0:
            return {}
        return {modality: round(count / total, 2) for modality, count in counts.items()}

    def _ensure_media(
        self,
        assets: List[LessonAsset],
        modality: str,
    ) -> List[LessonAsset]:
        media_assets = [deepcopy(asset) for asset in assets]
        media_needed = modality in {"visual", "video"}
        already_present = any(asset.media_type == modality for asset in media_assets)
        if media_needed and not already_present:
            media_type = "video" if modality == "video" else "image"
            payload = self.veo_3.execute(
                description=f"{self.profile.name} support asset for {self.profile.student_id}",
                media_type=media_type,
                theme=self._current_bundle.config.theme if self._current_bundle else None,
                accessibility=self.profile.accessibility_needs,
            )
            media_assets.append(
                LessonAsset(
                    asset_id=payload["asset_id"],
                    media_type=payload["media_type"],
                    description=payload["description"],
                    url=payload["url"],
                    thumbnail_url=payload["thumbnail_url"],
                    alt_text=payload["alt_text"],
                    accessibility_tags=list(payload.get("accessibility_tags", [])),
                )
            )
        return media_assets

    def _reteach_segment(
        self,
        segment: StudentSessionSegment,
        *,
        modality_override: Optional[str],
        support_hint: Optional[str],
    ) -> StudentSessionSegment:
        payload = self.nano_banana.execute(
            prompt=f"reteach {segment.title}",
            difficulty="support",
            focus_skills=segment.focus_skills,
            activity_count=1,
            modalities=[modality_override or segment.modality],
        )
        activity = payload["activities"][0]
        modality = modality_override or segment.modality
        supports = list(segment.supports)
        if support_hint and support_hint not in supports:
            supports.append(support_hint)
        supports.append("retrieval_prompt")
        notes = list(segment.notes)
        notes.append("Reteaching content generated from feedback.")

        return StudentSessionSegment(
            segment_id=segment.segment_id,
            title=segment.title,
            objective_id=segment.objective_id,
            modality=modality,
            difficulty="support",
            instructions=activity["instructions"],
            focus_skills=segment.focus_skills,
            supports=supports,
            media_assets=self._ensure_media(segment.media_assets, modality),
            formative_check=activity["formative_check"],
            notes=notes,
        )

    def _adjust_pace(self, current: float, direction: Optional[str]) -> float:
        if direction == "slower":
            return min(2.0, round(current * 1.1, 2))
        if direction == "faster":
            return max(0.5, round(current * 0.9, 2))
        return current

    def _build_extension_segment(self, action: Dict[str, str]) -> StudentSessionSegment:
        objective_id = action.get("objective_id")
        modality = action.get("modality", "project")
        payload = self.nano_banana.execute(
            prompt=f"extension for {objective_id or self.profile.student_id}",
            difficulty=action.get("difficulty", "extension"),
            activity_count=1,
            focus_skills=[],
            modalities=["project" if modality == "project" else modality],
        )
        activity = payload["activities"][0]
        media_assets = self._ensure_media([], modality)
        notes = ["Extension generated after high mastery feedback."]
        return StudentSessionSegment(
            segment_id=action.get("segment_id", f"{objective_id}-extension-{uuid4().hex[:4]}") or uuid4().hex,
            title=activity["title"],
            objective_id=objective_id or "enrichment",
            modality=modality,
            difficulty=activity["difficulty"],
            instructions=activity["instructions"],
            focus_skills=activity["focus_skills"],
            supports=["independent_exploration"],
            media_assets=media_assets,
            formative_check=activity["formative_check"],
            notes=notes,
        )


class FeedbackAggregatorAgent:
    """Aggregates student signals into actionable adjustments."""

    def summarize(self, signals: Iterable[FeedbackSignal]) -> FeedbackSummary:
        by_student: Dict[str, List[FeedbackSignal]] = defaultdict(list)
        by_objective: Dict[str, List[FeedbackSignal]] = defaultdict(list)
        for signal in signals:
            by_student[signal.student_id].append(signal)
            by_objective[signal.objective_id].append(signal)

        student_actions: Dict[str, List[Dict[str, str]]] = {}
        for student_id, student_signals in by_student.items():
            actions: List[Dict[str, str]] = []
            confusion_signals = [s for s in student_signals if s.signal_type == "confusion" and s.value >= 0.5]
            engagement_scores = [s.value for s in student_signals if s.signal_type == "engagement"]
            mastery_scores = [s.value for s in student_signals if s.signal_type == "mastery"]

            for signal in confusion_signals:
                actions.append(
                    {
                        "type": "reteach",
                        "segment_id": signal.segment_id,
                        "objective_id": signal.objective_id,
                        "modality": "visual",
                        "support": "worked_example",
                    }
                )

            if engagement_scores and sum(engagement_scores) / len(engagement_scores) < 0.5:
                actions.append({"type": "pace_adjustment", "pace": "slower"})

            if mastery_scores and not confusion_signals:
                average_mastery = sum(mastery_scores) / len(mastery_scores)
                if average_mastery >= 0.9:
                    top_objective = self._highest_mastery_objective(student_signals)
                    if top_objective:
                        actions.append(
                            {
                                "type": "extension",
                                "objective_id": top_objective,
                                "difficulty": "extension",
                                "modality": "project",
                            }
                        )

            if actions:
                student_actions[student_id] = actions

        objective_alerts: Dict[str, Dict[str, float]] = {}
        for objective_id, objective_signals in by_objective.items():
            confusion_count = sum(1 for s in objective_signals if s.signal_type == "confusion" and s.value >= 0.5)
            mastery_values = [s.value for s in objective_signals if s.signal_type == "mastery"]
            if confusion_count >= 1 or (mastery_values and sum(mastery_values) / len(mastery_values) < 0.6):
                objective_alerts[objective_id] = {
                    "confusion_count": float(confusion_count),
                    "average_mastery": round(sum(mastery_values) / len(mastery_values), 2) if mastery_values else 0.0,
                }

        cohort_notes = []
        if objective_alerts:
            highlights = ", ".join(
                f"{objective_id} (confusion {data['confusion_count']})"
                for objective_id, data in objective_alerts.items()
            )
            cohort_notes.append(f"Flag objectives for review: {highlights}.")

        return FeedbackSummary(
            student_actions=student_actions,
            objective_alerts=objective_alerts,
            cohort_notes=cohort_notes,
        )

    def _highest_mastery_objective(self, signals: List[FeedbackSignal]) -> Optional[str]:
        mastery_by_objective: Dict[str, List[float]] = defaultdict(list)
        for signal in signals:
            if signal.signal_type == "mastery":
                mastery_by_objective[signal.objective_id].append(signal.value)
        if not mastery_by_objective:
            return None
        objective_id, _ = max(
            mastery_by_objective.items(),
            key=lambda item: sum(item[1]) / len(item[1]),
        )
        return objective_id


class AdaptiveLessonOrchestrator:
    """Coordinates teacher, student, and feedback agents for adaptive lessons."""

    def __init__(self, tool_registry: Dict[str, object]):
        self.tool_registry = tool_registry
        self.nano_banana = self._ensure_tool("nano_banana", NanoBananaTool)
        self.veo_3 = self._ensure_tool("veo_3", Veo3Tool)
        self.teacher_agent = TeacherPlannerAgent(self.nano_banana, self.veo_3)
        self.feedback_agent = FeedbackAggregatorAgent()
        self.student_agents: Dict[str, StudentCompanionAgent] = {}

    def build_adaptive_lesson(
        self,
        config: LessonConfig,
        student_profiles: Iterable[StudentProfile],
    ) -> AdaptiveLesson:
        bundle = self.teacher_agent.generate_lesson_bundle(config)
        student_plans: Dict[str, StudentSessionPlan] = {}
        self.student_agents = {}

        for profile in student_profiles:
            agent = StudentCompanionAgent(profile, self.nano_banana, self.veo_3)
            student_plan = agent.create_session_plan(bundle)
            student_plans[profile.student_id] = student_plan
            self.student_agents[profile.student_id] = agent

        return AdaptiveLesson(bundle=bundle, student_plans=student_plans)

    def apply_feedback(
        self,
        lesson: AdaptiveLesson,
        signals: Iterable[FeedbackSignal],
    ) -> Tuple[FeedbackSummary, Dict[str, StudentSessionPlan]]:
        summary = self.feedback_agent.summarize(signals)
        plan_updates: Dict[str, StudentSessionPlan] = {}

        for student_id, actions in summary.student_actions.items():
            agent = self.student_agents.get(student_id)
            if not agent or student_id not in lesson.student_plans:
                continue
            updated_plan = agent.apply_adjustments(lesson.student_plans[student_id], actions)
            lesson.student_plans[student_id] = updated_plan
            plan_updates[student_id] = updated_plan

        return summary, plan_updates

    def _ensure_tool(self, name: str, factory):
        tool = self.tool_registry.get(name)
        if tool is None or not isinstance(tool, factory):
            tool = factory()
            self.tool_registry[name] = tool
        return tool


__all__ = [
    "AdaptiveLesson",
    "AdaptiveLessonOrchestrator",
    "FeedbackAggregatorAgent",
    "FeedbackSignal",
    "FeedbackSummary",
    "LessonAsset",
    "LessonBundle",
    "LessonConfig",
    "LessonObjective",
    "LessonSegment",
    "StudentCompanionAgent",
    "StudentProfile",
    "StudentSessionPlan",
    "StudentSessionSegment",
    "TeacherPlannerAgent",
]
