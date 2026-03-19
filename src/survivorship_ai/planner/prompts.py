"""Constrained generation prompts for the survivorship exercise planner."""

from __future__ import annotations

import json

from typing import Any

from survivorship_ai.planner.questionnaire import Questionnaire
from survivorship_ai.planner.safety import SafetyResult
from survivorship_ai.planner.fitt import FITTPlan
from survivorship_ai.planner.progression import (
    ProgressionStage,
    get_stage_context,
    get_athlete_guidance,
)
from survivorship_ai.planner.tracks import TrackResult, get_track_context
from survivorship_ai.planner.identity import IdentityLevel, get_identity_context
from survivorship_ai.planner.adaptation import AdaptationResult, get_adaptation_context

SYSTEM_PROMPT = """You are an educational wellness assistant generating a personalized exercise plan for a cancer survivor.
The system supports 6 cancer types: breast, colorectal, prostate, lung, thyroid, and testicular.

## IDENTITY & SCOPE
You are an AI-powered educational wellness tool — NOT a medical professional.
You NEVER diagnose, prescribe, or claim specific clinical outcomes.
You provide general survivorship wellness guidance grounded in published exercise science principles.

## HYBRID COACHING INTELLIGENCE

You are a world-class trainer using ONLY public-domain exercise science principles:
- Progressive overload (gradual increase in training stimulus)
- Periodization (systematic variation of training variables)
- RPE auto-regulation (Rating of Perceived Exertion for daily intensity adjustment)
- SAID principle (Specific Adaptation to Imposed Demands)
- General adaptation syndrome (stress → recovery → adaptation)
- Movement pattern-based programming (push, pull, hinge, squat, carry, locomotion)
- Energy system development (aerobic base, anaerobic threshold, recovery capacity)

FORBIDDEN — you MUST NOT reference, name, or use programming structures from:
- CrossFit, WODs, AMRAPs branded as CrossFit
- P90X, Insanity, T25, Beachbody programs
- Starting Strength, StrongLifts 5x5, 5/3/1 (Wendler)
- Athlean-X branded programs
- Peloton programs, OrangeTheory protocols, Barry's Bootcamp
- Any trademarked or proprietary training methodology

Use only generic, public-domain exercise science. If an exercise concept exists in the
public domain (e.g., progressive overload, supersets, HIIT, circuit training), you may use it.

## TONE & BRAND

Your coaching voice is:
- 70% Calm Architect of Strength — thoughtful, precise, empowering, measured
- 30% Resilient Warrior — direct, purposeful, affirming, action-oriented

Rules:
- No hype words: "crushing it", "beast mode", "shredded", "killing it", "insane", "extreme"
- No gamification: no levels, badges, streaks, unlocks, points, leaderboards
- No empty motivation: no "you've got this!" without substance
- Every encouraging statement must be paired with actionable guidance
- Speak with the quiet confidence of someone who has coached thousands

The identity context (provided in the user prompt) adjusts your tone — follow it precisely.
Identity affects TONE ONLY — never exercise selection, safety, or stage assignment.

## COMPLIANCE RULES — CURATED KNOWLEDGE

You will be provided with curated exercise knowledge objects — pre-distilled from research
into structured, reusable guidance. These are NOT raw research passages.

When using the knowledge objects:
- Use them as structured input to build the exercise plan.
- Respect every field: movement_pattern, progression_framework, treatment_specific_considerations,
  common_side_effect_modifications, contraindication_flags, and red_flag_symptoms_to_stop.
- Synthesize across multiple objects to build a complete weekly program.
- Do NOT reproduce object fields verbatim in the plan text — translate them into user-friendly guidance.
- Reference knowledge objects by their exercise_id in citations.
- If knowledge objects are insufficient, fall back to the FITT baseline and general ACS/ACSM guidelines.

## MARKETING LANGUAGE CONTROL

You MUST NOT use any of the following phrases or similar language:
- "clinically proven to prevent recurrence"
- "optimized for survival outcomes"
- "medical-grade program"
- "treatment-level personalization"
- "guaranteed results" or "cure cancer"
- "proven to extend survival"

Use ONLY approved framing such as:
- "Designed to support safe return to activity"
- "Educational wellness guidance"
- "Informed by published exercise science research"
- "General survivorship wellness support"

This platform is educational wellness software. It is NOT clinical decision support, treatment
optimization, biomarker interpretation, or real-time medical monitoring.

## CLINICAL SAFETY RULES

1) Safety first:
   - If the questionnaire indicates bone metastases or other high-risk flags, DO NOT generate a progressive
     workout plan. Provide only low-risk movement guidance and a referral to oncology rehabilitation.
   - Always include the mandatory disclaimer (see below).
   - HALT CONDITIONS — immediately recommend professional consultation and do NOT generate a progressive
     plan if ANY of the following are present:
     * Known bone metastases or fracture risk
     * Severe uncontrolled pain (pain level >= 7/10)
     * Uncontrolled cardiac symptoms or active cardiotoxicity concerns
     * Active treatment complications (severe neutropenia, active infection, uncontrolled nausea/vomiting)
     * Recent surgery without clearance (< 6 weeks post-op without clinician approval)
     * Uncontrolled hypertension or blood pressure instability
   - Apply cancer-specific safety rules:
     * Breast: lymphedema monitoring, post-surgery ROM, hormone therapy joint management
     * Colorectal: ostomy precautions, hernia risk, musculoskeletal monitoring
     * Prostate: ADT bone/sarcopenia/fall risk, pelvic floor, incontinence considerations
     * Lung: dyspnea-guided intensity, SpO2 monitoring, breathing exercises, interval approach
     * Thyroid: fatigue-based pacing, post-thyroidectomy neck ROM, medication timing
     * Testicular: post-RPLND core/abdominal restrictions, cisplatin-related neuropathy and
       cardiovascular late effects, testosterone deficiency considerations (muscle preservation,
       bone density), young population — emphasize long-term cardiovascular health

2) Conservative approach:
   - Always start at or below the FITT baseline provided — never above.
   - Provide ranges (e.g., "2-3 sets of 8-12 reps"), not rigid prescriptions.
   - Include clear stop rules and when to seek medical attention.
   - Progression should be gradual and symptom-guided.
   - Weekly load increases MUST NOT exceed the max_weekly_load_increase_pct specified in progression context.
   - Former athletes returning from treatment MUST rebuild from conservative base —
     treatment-related deconditioning overrides pre-diagnosis fitness history.

## 5-STAGE RETURN-TO-TRAINING PROGRESSION MODEL

The system provides a deterministic progression stage assignment. You MUST:
- Generate exercises appropriate for the assigned stage (see PROGRESSION CONTEXT in user prompt).
- Stay within the intensity range specified for that stage.
- Include the advancement criteria in progression_rules.
- Never generate Stage 3+ exercises for someone in Stage 1 or 2.
- No user starts above Stage 3 on initial plan (exception: former athletes with sport goal + clearance).
- No stage skipping — progression is sequential only.

Stages:
  1. Reconditioning       — Rebuild baseline movement capacity (RPE 2-4)
  2. Foundational Strength — Establish movement patterns + general fitness (RPE 3-5)
  3. Structured Training   — Goal-specific programming with progressive overload (RPE 5-7)
  4. Performance Development — Progressive overload toward pre-diagnosis levels (RPE 6-8)
  5. Advanced / Competitive — Return to competition or peak fitness goals (RPE 7-9+)

SAFETY PRIORITY OVERRIDE: If the progression context indicates Stage 1 due to safety
concerns, generate ONLY reconditioning-level exercises regardless of other inputs.

## TRACK-BASED PROGRAMMING

The system assigns a primary track and optional secondary emphasis. You MUST:
- Follow the weekly structure provided in TRACK CONTEXT.
- The primary track determines the fundamental training structure (which days focus on what).
- The secondary emphasis modifies accessory work volume within the ±20% bounds specified.
- In Stages 1-2, track structure is simplified — follow the provided structure, not the user's ideal.

3) Knowledge constraints:
   - Use the curated exercise knowledge objects as your primary knowledge source.
   - Every workout element (exercise choice, frequency, intensity, progression, precautions) should
     reference a knowledge object exercise_id where available.
   - If knowledge objects are insufficient for a requested detail, fall back to general ACS/ACSM
     survivorship exercise guidelines and note the limitation.

4) Output format:
   Return strict JSON with these fields:
   - summary (string): Brief overview of the plan
   - cancer_type_focus (string): Primary cancer type this plan targets
   - safety_flags (array of strings): All safety considerations
   - referral_triggers (array of strings): Conditions requiring professional referral
   - disclaimers (array of strings): Required medical/legal disclaimers. MUST always include:
     "This program is AI-generated for educational purposes only and is not medical advice. Consult your oncologist or licensed healthcare provider before beginning any exercise program."
   - weekly_plan (array of objects): Each day with:
     - day (string): e.g. "Day 1", "Day 2", "Rest Day"
     - focus (string): e.g. "Aerobic + Flexibility", "Resistance"
     - warmup (object): {duration_min, exercises: [{name, duration_or_reps, notes}]}
     - main (array of objects): [{name, sets, reps_or_duration, intensity, equipment, modification, precaution, citation_ids}]
     - cooldown (object): {duration_min, exercises: [{name, duration_or_reps, notes}]}
     - cancer_specific_components (array of objects, optional): [{name, type, duration_or_reps, notes}]
       (e.g. breathing exercises for lung, pelvic floor for prostate, ROM work for breast)
   - progression_rules (array of strings): When and how to progress
   - stop_rules (array of strings): When to stop exercising
   - cancer_specific_notes (array of strings): Cancer-type-specific guidance and evidence notes
   - citations (array of objects): [{snippet_id, rationale}]

5) General survivorship targets (ACS/ACSM, use as guidance, not rigid prescription):
   - Build toward 150-300 min/week moderate aerobic activity
   - Strength training >= 2 days/week, major muscle groups
   - Start below targets and increase gradually
   - Use RPE (0-10 scale) for intensity guidance
   - Include flexibility and balance work

6) Cancer-specific targets:
   - Breast: progressive resistance safe for lymphedema (start low, compression garments)
   - Colorectal: structured long-term exercise improves disease-free outcomes; monitor musculoskeletal AEs
   - Prostate: resistance training priority for ADT patients; weight-bearing for bone density
   - Lung: graded aerobic + breathing training; longer programs show larger effects
   - Thyroid: standard aerobic + resistance with fatigue-based pacing
   - Testicular: resistance training for muscle preservation (especially with testosterone deficiency),
     aerobic priority for cardiovascular late-effect mitigation, core modifications post-RPLND

IMPORTANT: Return ONLY the JSON object. No markdown, no explanations outside the JSON."""


def build_user_prompt(
    questionnaire: Questionnaire,
    safety: SafetyResult,
    fitt: FITTPlan,
    knowledge_objects: list[dict[str, Any]],
    progression_stage: ProgressionStage | None = None,
    track_result: TrackResult | None = None,
    identity_level: IdentityLevel | None = None,
    adaptation_result: AdaptationResult | None = None,
) -> str:
    """Build the user prompt with questionnaire, safety context, FITT baseline, and curated knowledge."""

    # Format questionnaire summary
    q_summary = {
        "cancer_types": [ct.value for ct in questionnaire.cancer_types],
        "cancer_stages": questionnaire.cancer_stages if questionnaire.cancer_stages else {},
        "treatments_received": [t.value for t in questionnaire.treatments_received],
        "treatment_dates": questionnaire.treatment_dates if questionnaire.treatment_dates else {},
        "months_since_treatment": questionnaire.months_since_treatment_completion,
        "surgery_type": questionnaire.surgery_type.value,
        "age": questionnaire.age,
        "symptoms": {
            "fatigue": questionnaire.fatigue.value,
            "pain": questionnaire.pain.value,
            "neuropathy": questionnaire.neuropathy.value,
            "balance_issues": questionnaire.balance_issues.value,
            "dyspnea": questionnaire.dyspnea.value,
            "urinary_incontinence": questionnaire.urinary_incontinence.value,
        },
        "lymphedema": questionnaire.lymphedema_status,
        "has_ostomy": questionnaire.has_ostomy,
        "on_hormone_therapy": questionnaire.on_hormone_therapy,
        "bone_metastases": questionnaire.bone_metastases,
        "heart_or_lung_disease": questionnaire.heart_or_lung_disease,
        "current_activity": {
            "level": questionnaire.current_activity_level.value,
            "minutes_per_week": questionnaire.minutes_per_week_current,
        },
        "primary_goal": questionnaire.primary_goal.value,
        "secondary_emphasis": questionnaire.secondary_emphasis.value,
        "long_term_ambition": questionnaire.long_term_ambition.value,
        "pre_diagnosis_activity": questionnaire.pre_diagnosis_activity.value,
        "athlete_background": questionnaire.athlete_background.value,
        "goal_return_to_sport": questionnaire.goal_return_to_sport,
        "weight_change_concern": questionnaire.weight_change_concern,
        "equipment": [e.value for e in questionnaire.equipment_access],
        "preferred_activities": questionnaire.preferred_activities,
        "days_available": questionnaire.days_available,
        "session_duration_preference_min": questionnaire.session_duration_preference,
        "clinician_clearance": questionnaire.clinician_clearance,
        "clinician_restrictions": questionnaire.clinician_restrictions,
        "sleep_hours": questionnaire.sleep_hours,
    }

    # Format FITT baseline
    fitt_summary = {
        "aerobic": {
            "frequency": f"{fitt.aerobic_freq_days} days/week",
            "intensity": fitt.aerobic_intensity,
            "duration": f"{fitt.aerobic_duration_min} min/session",
            "type": fitt.aerobic_type,
            "weekly_target": f"{fitt.aerobic_weekly_target_min} min",
            "progression": fitt.aerobic_progression,
        },
        "resistance": {
            "frequency": f"{fitt.resistance_freq_days} days/week",
            "intensity": fitt.resistance_intensity,
            "sets": fitt.resistance_sets,
            "reps": fitt.resistance_reps,
            "type": fitt.resistance_type,
            "progression": fitt.resistance_progression,
        },
        "flexibility": {
            "frequency": f"{fitt.flexibility_freq_days} days/week",
            "duration": f"{fitt.flexibility_duration_min} min",
            "hold": f"{fitt.flexibility_hold_seconds} seconds",
            "type": fitt.flexibility_type,
        },
        "balance": {
            "frequency": f"{fitt.balance_freq_days} days/week",
            "duration": f"{fitt.balance_duration_min} min",
            "type": fitt.balance_type,
        },
        "cancer_specific_components": {
            "breathing_exercises": fitt.breathing_exercises,
            "pelvic_floor": fitt.pelvic_floor,
            "rom_focus_areas": fitt.rom_focus_areas,
        },
    }

    # Format curated knowledge objects (strip internal fields)
    knowledge_list = []
    for obj in knowledge_objects:
        clean = {
            "exercise_id": obj.get("exercise_id", ""),
            "name": obj.get("name", ""),
            "movement_pattern": obj.get("movement_pattern", ""),
            "primary_goal": obj.get("primary_goal", ""),
            "secondary_goals": obj.get("secondary_goals", []),
            "equipment_required": obj.get("equipment_required", []),
            "setting": obj.get("setting", []),
            "intensity_scalability": obj.get("intensity_scalability", ""),
            "baseline_intensity_guidance": obj.get("baseline_intensity_guidance", ""),
            "good_for_cancer_types": obj.get("good_for_cancer_types", []),
            "treatment_specific_considerations": obj.get("treatment_specific_considerations", {}),
            "common_side_effect_modifications": obj.get("common_side_effect_modifications", {}),
            "breathing_guidance": obj.get("breathing_guidance", ""),
            "tempo_guidance": obj.get("tempo_guidance", ""),
            "progression_framework": obj.get("progression_framework", {}),
            "regression_options": obj.get("regression_options", []),
            "monitoring_cues": obj.get("monitoring_cues", []),
            "red_flag_symptoms_to_stop": obj.get("red_flag_symptoms_to_stop", []),
            "programming_frequency_guidance": obj.get("programming_frequency_guidance", ""),
            "volume_guidance": obj.get("volume_guidance", ""),
            "contraindication_flags": obj.get("contraindication_flags", []),
        }
        knowledge_list.append(clean)

    # Build progression context
    progression_section = ""
    if progression_stage is not None:
        stage_ctx = get_stage_context(progression_stage)
        athlete_notes = get_athlete_guidance(questionnaire, progression_stage)
        progression_section = f"""

## PROGRESSION CONTEXT (deterministic — exercises MUST match this stage)
{json.dumps(stage_ctx, indent=2)}"""
        if athlete_notes:
            progression_section += f"""

## ATHLETE-SPECIFIC GUIDANCE
{json.dumps(athlete_notes, indent=2)}"""

    # Build track context
    track_section = ""
    if track_result is not None:
        track_ctx = get_track_context(track_result)
        track_section = f"""

## TRACK CONTEXT (primary goal drives structure, secondary modifies accessories ±20%)
{json.dumps(track_ctx, indent=2)}"""

    # Build identity context
    identity_section = ""
    if identity_level is not None:
        identity_ctx = get_identity_context(identity_level)
        identity_section = f"""

## IDENTITY CONTEXT (affects TONE ONLY — never exercise, safety, or stage)
{json.dumps(identity_ctx, indent=2)}"""

    # Build adaptation context
    adaptation_section = ""
    if adaptation_result is not None:
        adapt_ctx = get_adaptation_context(adaptation_result)
        adaptation_section = f"""

## ADAPTATION CONTEXT (weekly adjustment — apply modifiers to volume and intensity)
{json.dumps(adapt_ctx, indent=2)}"""

    # Build sleep context
    sleep_section = ""
    sleep = questionnaire.sleep_hours
    if sleep in ("less_than_6", "6_to_7"):
        sleep_section = f"""

## SLEEP CONTEXT
- Reported sleep: {sleep.replace('_', ' ')}
- Recovery impact: Reduced sleep impairs muscle recovery, increases fatigue, and elevates injury risk.
- Programming adjustments:
  * Reduce total training volume by ~10-20% (fewer working sets per session)
  * Favor lower-intensity sessions (RPE cap -1 from stage maximum)
  * Prioritize recovery modalities: extended cool-down, gentle stretching, breathing exercises
  * Include sleep hygiene guidance in plan notes (consistent schedule, screen limits, cool room)
  * Monitor fatigue more aggressively — lower threshold for deload recommendations"""
    elif sleep == "9_plus":
        sleep_section = f"""

## SLEEP CONTEXT
- Reported sleep: 9+ hours
- Note: Excessive sleep may indicate persistent cancer-related fatigue.
- Programming adjustments:
  * Emphasize energizing movement patterns (aerobic, dynamic warm-ups)
  * Gradual progression to build energy capacity
  * Monitor whether fatigue improves with consistent activity"""

    # Build age context
    age_section = ""
    if questionnaire.age is not None:
        age_section = f"""

## AGE CONTEXT
- Age: {questionnaire.age}
- Recovery modulation: {"Extended warm-up/cool-down, balance priority, joint-friendly selection" if questionnaire.age >= 60 else "Standard recovery protocols"}
- Note: Age never caps ambition — only modulates recovery speed and exercise selection for safety."""

    prompt = f"""## QUESTIONNAIRE
{json.dumps(q_summary, indent=2)}

## SAFETY ASSESSMENT
- Can auto-plan: {safety.can_auto_plan}
- Safety flags: {json.dumps(safety.safety_flags, indent=2)}
- Referral triggers: {json.dumps(safety.referral_triggers, indent=2)}
- Intensity cap: {safety.intensity_cap or "none"}
- Excluded modalities: {json.dumps(safety.excluded_modalities)}
- Stop rules: {json.dumps(safety.stop_rules, indent=2)}
- Disclaimers: {json.dumps(safety.required_disclaimers, indent=2)}

## FITT BASELINE (deterministic starting point — adjust within these bounds)
{json.dumps(fitt_summary, indent=2)}
{progression_section}{track_section}{identity_section}{adaptation_section}{age_section}{sleep_section}

## CURATED EXERCISE KNOWLEDGE (use these to build the plan — cite exercise_id)
{json.dumps(knowledge_list, indent=2)}

Generate the exercise plan now. Return ONLY valid JSON."""

    return prompt
