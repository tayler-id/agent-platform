from agent_platform.core.adaptive_learning import (
    AdaptiveLessonOrchestrator,
    FeedbackSignal,
    LessonConfig,
    LessonObjective,
    StudentProfile,
    TeacherPlannerAgent,
    StudentCompanionAgent,
)
from agent_platform.core.tools.nano_banana import NanoBananaTool
from agent_platform.core.tools.veo3 import Veo3Tool


def build_base_config():
    return LessonConfig(
        topic="Fractions",
        grade_level="3",
        duration_minutes=45,
        standards=["MATH.3.NF.1"],
        objectives=[
            LessonObjective(
                id="obj1",
                description="Represent fractions on a number line",
                focus_skills=["number sense", "visual reasoning"],
                requires_visuals=True,
            )
        ],
        theme="space adventures",
    )


def test_teacher_agent_generates_bundle_with_assets():
    nano = NanoBananaTool()
    veo = Veo3Tool()
    teacher = TeacherPlannerAgent(nano, veo)
    bundle = teacher.generate_lesson_bundle(build_base_config())

    assert bundle.segments, "Teacher planner should create lesson segments"
    assert any(segment.media_assets for segment in bundle.segments), "Visual requirement should create assets"
    assert bundle.assessments, "Assessments should be generated from Nano Banana"


def test_student_agent_personalizes_plan():
    nano = NanoBananaTool()
    veo = Veo3Tool()
    teacher = TeacherPlannerAgent(nano, veo)
    bundle = teacher.generate_lesson_bundle(build_base_config())

    profile = StudentProfile(
        student_id="stu-1",
        name="Jay",
        reading_level="below",
        language="en",
        accessibility_needs=["read_aloud"],
        preferred_modalities=["visual"],
        pace_multiplier=0.8,
        support_needs=["movement"],
    )

    companion = StudentCompanionAgent(profile, nano, veo)
    plan = companion.create_session_plan(bundle)

    assert plan.pace_multiplier == 0.8
    assert any("read_aloud" in support for segment in plan.segments for support in segment.supports)
    assert any(segment.modality == "visual" for segment in plan.segments)
    assert any(segment.notes for segment in plan.segments), "Personalization should append notes"


def test_orchestrator_feedback_loop_updates_plan():
    orchestrator = AdaptiveLessonOrchestrator(tool_registry={})
    config = build_base_config()
    profiles = [
        StudentProfile(
            student_id="stu-1",
            name="Lena",
            reading_level="on_level",
            language="en",
            accessibility_needs=[],
            preferred_modalities=[],
            pace_multiplier=1.0,
        )
    ]

    lesson = orchestrator.build_adaptive_lesson(config, profiles)
    base_plan = lesson.student_plans["stu-1"]
    first_segment = base_plan.segments[0]

    signals = [
        FeedbackSignal(
            student_id="stu-1",
            segment_id=first_segment.segment_id,
            objective_id=first_segment.objective_id,
            signal_type="confusion",
            value=1.0,
            notes="Struggled with the number line example",
        ),
        FeedbackSignal(
            student_id="stu-1",
            segment_id=first_segment.segment_id,
            objective_id=first_segment.objective_id,
            signal_type="engagement",
            value=0.3,
        ),
    ]

    summary, updates = orchestrator.apply_feedback(lesson, signals)

    assert "stu-1" in summary.student_actions
    assert "obj1" in summary.objective_alerts
    assert "stu-1" in updates

    updated_plan = updates["stu-1"]
    assert updated_plan.pace_multiplier > base_plan.pace_multiplier
    assert any("Reteaching" in note for note in updated_plan.segments[0].notes)
    assert updated_plan.segments[0].modality in {"visual", "video"}
