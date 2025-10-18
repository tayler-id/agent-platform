"""CLI demo for the adaptive learning orchestrator."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Iterable, List, Sequence

from agent_platform.core.adaptive_learning import (
    AdaptiveLessonOrchestrator,
    FeedbackSignal,
    LessonConfig,
    LessonObjective,
    StudentProfile,
)


def _default_config() -> LessonConfig:
    return LessonConfig(
        topic="Fractions on a Number Line",
        grade_level="3",
        duration_minutes=45,
        standards=["MATH.3.NF.1"],
        objectives=[
            LessonObjective(
                id="obj-1",
                description="Represent fractions on a number line between 0 and 1",
                focus_skills=["number sense", "visual reasoning"],
                requires_visuals=True,
                difficulty="on_level",
            ),
            LessonObjective(
                id="obj-2",
                description="Compare fractions with like denominators",
                focus_skills=["comparison", "reasoning"],
                requires_visuals=False,
                difficulty="on_level",
            ),
        ],
        teacher_notes="Lean on visuals early and spiral toward abstract reasoning.",
        theme="space adventures",
    )


def _default_students() -> List[StudentProfile]:
    return [
        StudentProfile(
            student_id="stu-1",
            name="Jay",
            reading_level="below",
            language="en",
            accessibility_needs=["read_aloud"],
            preferred_modalities=["visual", "movement"],
            pace_multiplier=0.85,
            interests=["rockets", "comics"],
            support_needs=["movement", "confidence"],
        ),
        StudentProfile(
            student_id="stu-2",
            name="Amira",
            reading_level="above",
            language="en",
            accessibility_needs=[],
            preferred_modalities=["discussion", "writing"],
            pace_multiplier=1.1,
            interests=["mysteries", "puzzles"],
            support_needs=["challenge"],
        ),
    ]


def _default_feedback() -> List[FeedbackSignal]:
    return [
        FeedbackSignal(
            student_id="stu-1",
            segment_id="obj-1-seg-0",
            objective_id="obj-1",
            signal_type="confusion",
            value=0.9,
            notes="Jay lost track placing 3/4 on the number line.",
        ),
        FeedbackSignal(
            student_id="stu-1",
            segment_id="obj-1-seg-0",
            objective_id="obj-1",
            signal_type="engagement",
            value=0.4,
        ),
        FeedbackSignal(
            student_id="stu-2",
            segment_id="obj-1-seg-1",
            objective_id="obj-1",
            signal_type="mastery",
            value=0.8,
            notes="Ready to move on to comparisons.",
        ),
    ]


def _load_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _load_config(path: Path | None) -> LessonConfig:
    if not path:
        return _default_config()

    payload = _load_json(path)
    objectives = [
        LessonObjective(
            id=obj["id"],
            description=obj["description"],
            focus_skills=list(obj.get("focus_skills", [])),
            requires_visuals=bool(obj.get("requires_visuals", False)),
            difficulty=obj.get("difficulty", "on_level"),
        )
        for obj in payload["objectives"]
    ]

    return LessonConfig(
        topic=payload["topic"],
        grade_level=str(payload["grade_level"]),
        duration_minutes=int(payload["duration_minutes"]),
        standards=list(payload.get("standards", [])),
        objectives=objectives,
        teacher_notes=payload.get("teacher_notes", ""),
        theme=payload.get("theme"),
    )


def _load_students(path: Path | None) -> List[StudentProfile]:
    if not path:
        return _default_students()

    payload = _load_json(path)
    return [
        StudentProfile(
            student_id=item["student_id"],
            name=item.get("name", item["student_id"]),
            reading_level=item.get("reading_level", "on_level"),
            language=item.get("language", "en"),
            accessibility_needs=list(item.get("accessibility_needs", [])),
            preferred_modalities=list(item.get("preferred_modalities", [])),
            pace_multiplier=float(item.get("pace_multiplier", 1.0)),
            interests=list(item.get("interests", [])),
            support_needs=list(item.get("support_needs", [])),
        )
        for item in payload
    ]


def _load_feedback(path: Path | None) -> List[FeedbackSignal]:
    if not path:
        return _default_feedback()

    payload = _load_json(path)
    return [
        FeedbackSignal(
            student_id=item["student_id"],
            segment_id=item["segment_id"],
            objective_id=item["objective_id"],
            signal_type=item["signal_type"],
            value=float(item["value"]),
            notes=item.get("notes", ""),
        )
        for item in payload
    ]


def _print_bundle(config: LessonConfig):
    print("=== Adaptive Lesson Demo ===")
    print(f"Topic: {config.topic} (Grade {config.grade_level})")
    if config.theme:
        print(f"Theme: {config.theme}")
    if config.teacher_notes:
        print(f"Teacher notes: {config.teacher_notes}")
    print()


def _print_student_plans(
    students: Sequence[StudentProfile],
    plans: Iterable[tuple[str, dict]],
):
    student_lookup = {student.student_id: student for student in students}
    for student_id, plan in plans:
        profile = student_lookup.get(student_id)
        label = f"{profile.name} ({student_id})" if profile else student_id
        print(f"--- Plan for {label} ---")
        print(f"Pace multiplier: {plan['pace_multiplier']:.2f}")
        modalities = ", ".join(
            f"{modality}: {share:.0%}" for modality, share in plan["modality_mix"].items()
        )
        if modalities:
            print(f"Modality mix: {modalities}")
        print(f"Reflection prompt: {plan['reflection_prompt']}")
        print("Segments:")
        for segment in plan["segments"]:
            print(f"  • {segment['title']} [{segment['modality']}] - {segment['difficulty']}")
            if segment["supports"]:
                print(f"    Supports: {', '.join(segment['supports'])}")
            if segment["media_assets"]:
                asset_descriptions = ", ".join(
                    asset["description"] for asset in segment["media_assets"]
                )
                print(f"    Media: {asset_descriptions}")
            if segment["notes"]:
                print(f"    Notes: {'; '.join(segment['notes'])}")
        print()


def _print_feedback(summary: dict):
    print("=== Feedback Summary ===")
    for student_id, actions in summary.get("student_actions", {}).items():
        print(f"Student {student_id} actions:")
        for action in actions:
            action_type = action.get("type", "action")
            extras = [
                f"{key}={value}"
                for key, value in action.items()
                if key != "type"
            ]
            detail = f" ({', '.join(extras)})" if extras else ""
            print(f"  - {action_type}{detail}")
    if summary.get("objective_alerts"):
        print("Objective alerts:")
        for objective_id, stats in summary["objective_alerts"].items():
            details = ", ".join(f"{k}={v:.2f}" for k, v in stats.items())
            print(f"  {objective_id}: {details}")
    if summary.get("cohort_notes"):
        print("Cohort notes:")
        for note in summary["cohort_notes"]:
            print(f"  • {note}")
    print()


def run_demo(
    *,
    config_path: Path | None = None,
    students_path: Path | None = None,
    feedback_path: Path | None = None,
    skip_feedback: bool = False,
):
    config = _load_config(config_path)
    students = _load_students(students_path)

    orchestrator = AdaptiveLessonOrchestrator(tool_registry={})
    lesson = orchestrator.build_adaptive_lesson(config, students)

    _print_bundle(config)

    plans_as_dicts = [
        (student_id, asdict(plan))
        for student_id, plan in lesson.student_plans.items()
    ]
    _print_student_plans(students, plans_as_dicts)

    if skip_feedback:
        return

    signals = _load_feedback(feedback_path)
    summary, updates = orchestrator.apply_feedback(lesson, signals)
    _print_feedback(asdict(summary))

    if updates:
        print("=== Updated Plans ===")
        updated_dicts = [
            (student_id, asdict(plan)) for student_id, plan in updates.items()
        ]
        _print_student_plans(students, updated_dicts)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate an adaptive lesson bundle with optional feedback-driven "
            "adjustments. Provide JSON payloads to customize the lesson, "
            "students, or feedback events."
        )
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Path to a lesson configuration JSON file.",
    )
    parser.add_argument(
        "--students",
        type=Path,
        help="Path to a JSON array of student profiles.",
    )
    parser.add_argument(
        "--feedback",
        type=Path,
        help="Path to a JSON array of feedback signals.",
    )
    parser.add_argument(
        "--skip-feedback",
        action="store_true",
        help="Build the lesson without applying feedback adjustments.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    parser = build_argument_parser()
    args = parser.parse_args(argv)
    run_demo(
        config_path=args.config,
        students_path=args.students,
        feedback_path=args.feedback,
        skip_feedback=args.skip_feedback,
    )


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    main()

