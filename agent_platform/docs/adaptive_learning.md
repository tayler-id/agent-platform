# Adaptive Learning Lesson Orchestration

## Overview
This document describes how the platform enables teachers to rapidly produce adaptive lesson plans while letting each child learn through a personalized AI agent experience. The workflow combines teacher-facing productivity tools, student-facing copilots, and shared content services powered by multimodal generation APIs.

## Key Services and APIs
- **Nano Banana API**: Lightweight text generation for fast brainstorming, activity drafting, and formative assessment prompts.
- **Veo 3 API**: High fidelity image and video generation used to produce personalized visual explanations, interactive storyboards, and quick recap clips.
- **Platform Tool Registry**: Registers both APIs as callable tools so that teacher and student agents can request media generation on demand.

## Actors
- **Teacher Planner Agent**: Assists teachers with lesson authoring, pacing guides, and differentiation strategies. It orchestrates Nano Banana and Veo 3 calls to produce base content bundles.
- **Student Companion Agents**: One agent per child that adapts tone, pacing, and modality in real-time. Each agent inherits the teacher’s baseline lesson bundle but layers continuous diagnostics and reinforcement on top.
- **Feedback Aggregator Agent**: Monitors student progress signals, summarizes challenges, and pushes actionable adjustments back to the Teacher Planner Agent.

## Teacher Workflow
1. **Intent Capture**
   - Teacher specifies learning objectives, required standards, available class time, and student personas (reading level, language preferences, accessibility flags).
   - Teacher can upload existing materials (slides, worksheets). The Teacher Planner Agent tags and catalogs them for reuse.

2. **Rapid Drafting (Nano Banana)**
   - Teacher Planner Agent calls Nano Banana to produce:
     - Overview narratives and learning hooks.
     - Differentiated practice activities at varied difficulty tiers.
     - Discussion questions and reflection prompts.
   - Drafts appear in a structured editor where teachers tweak wording with inline suggestions from the agent.

3. **Multimodal Asset Generation (Veo 3)**
   - Teacher selects segments that require visualization.
   - Teacher Planner Agent invokes Veo 3 to generate:
     - Custom illustrations matched to classroom themes.
     - Short explainer videos or looping animations.
     - Step-by-step visual guides for procedures.
   - Assets are stored with metadata (reading level tags, accessibility descriptors, alt text). The marketplace makes reusable packs available to other educators.

4. **Lesson Publishing**
   - Teacher approves the compiled lesson package (text, images, video, assessments).
   - Platform generates a canonical “source lesson” plus per-student agent profiles seeded with relevant constraints.

## Student Experience
1. **Onboarding Survey**
   - Student Companion Agent conducts a quick conversational check-in to gauge mood, prior knowledge, and preferred modalities.
   - Responses populate the student profile (confidence scores, attention span estimate, language preferences).

2. **Adaptive Delivery Loop**
   - Agent presents content slices sized to the student’s attention window.
   - After each interaction, the agent:
     - Records comprehension signals (response latency, correctness, expressed confusion).
     - Requests follow-up Nano Banana prompts for reteaching, enrichment, or analogies.
     - Generates Veo 3 visuals or micro-videos if the student benefits from more imagery or motion.

3. **Challenge Detection & Support**
   - If repeated misunderstandings occur, the agent triggers scaffolded hints and slower pacing.
   - Breakthrough detections shift the agent into enrichment mode (harder questions, extension projects).
   - All adjustments are logged with rationale so the teacher can audit decisions.

4. **Reflection & Feedback**
   - Session ends with a multimodal summary (text recap + Veo 3 generated comic or video).
   - Student rates their understanding and effort; free-form comments are analyzed to refine future sessions.

## Teacher Insights Dashboard
- Aggregates per-student trajectories, highlighting:
  - Mastery estimates and confidence trends.
  - Content types yielding the highest engagement (text, image, video).
  - Suggested regrouping or intervention strategies based on shared obstacles.
- Provides quick actions:
  - Approve/decline agent-suggested adjustments for upcoming sessions.
  - Request new media assets across multiple student agents simultaneously.
  - Export individualized learning journals for family communication.

## Data & Privacy Controls
- Fine-grained permissions ensure student agents can only read their own data while the teacher retains oversight.
- All media generation requests are logged with context, enabling administrators to review prompts and outputs.
- Students can request a reset of their agent persona while preserving mastery history for accountability.

## Implementation Notes
- Register Nano Banana and Veo 3 tools using the existing tool registry interface so they are available to both teacher and student agent configurations.
- Extend agent metadata schemas to include differentiation parameters (modality preference, pacing multipliers, scaffolding rules).
- Use the marketplace listing format to package high-performing lesson templates and multimedia bundles for other educators.
