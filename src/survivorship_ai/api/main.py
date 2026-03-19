"""FastAPI application — POST /plan endpoint."""

from __future__ import annotations

import json
import logging
import re

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from survivorship_ai.planner.questionnaire import Questionnaire
from survivorship_ai.planner.safety import run_safety_gate
from survivorship_ai.planner.fitt import generate_fitt_baseline
from survivorship_ai.planner.knowledge_loader import (
    load_exercise_knowledge,
    get_knowledge_version,
    get_all_exercise_ids,
)
from survivorship_ai.planner.progression import (
    determine_progression_stage,
    get_stage_context,
    STAGE_DESCRIPTIONS,
)
from survivorship_ai.planner.tracks import determine_tracks, get_track_context
from survivorship_ai.planner.identity import determine_identity_level, get_identity_context
from survivorship_ai.planner.adaptation import (
    determine_adaptation,
    get_adaptation_context,
    RecoveryCheckIn,
    apply_mental_health_adjustment,
)
from survivorship_ai.planner.validation import validate_plan, validate_mental_health_content
from survivorship_ai.planner.prompts import SYSTEM_PROMPT, build_user_prompt
from survivorship_ai.planner.nutrition_prompts import (
    NUTRITION_SYSTEM_PROMPT,
    build_nutrition_user_prompt,
)
from survivorship_ai.planner.mental_health_prompts import (
    JOURNAL_REFLECTION_SYSTEM_PROMPT,
    build_journal_reflection_prompt,
    detect_self_harm,
    CRISIS_RESPONSE_TEMPLATE,
)
from survivorship_ai.api.deps import generate_plan_text
from survivorship_ai.compliance import (
    MANDATORY_EXERCISE_DISCLAIMER,
    MANDATORY_NUTRITION_DISCLAIMER,
    MANDATORY_MENTAL_HEALTH_DISCLAIMER,
    check_banned_phrases,
    log_safety_gate_event,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# S7 — Use centralized mandatory disclaimer
MANDATORY_DISCLAIMER = MANDATORY_EXERCISE_DISCLAIMER

app = FastAPI(
    title="Survivorship Exercise AI",
    description="Evidence-grounded exercise plan generator for cancer survivors",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PlanRequest(BaseModel):
    questionnaire: Questionnaire
    top_k: int = Field(default=10, ge=1, le=20, description="Number of curated knowledge objects to use")
    recovery_check_in: dict | None = Field(default=None, description="Optional mental health recovery check-in")


class PlanResponse(BaseModel):
    plan: dict
    safety_flags: list[str]
    referral_triggers: list[str]
    knowledge_objects_used: int
    curated_object_ids_used: list[str]
    fitt_baseline: dict
    progression_stage: str
    progression_context: dict
    primary_track: str
    secondary_emphasis: str
    identity_level: str
    adaptation_decision: str
    age_adaptive_notes: list[str]
    knowledge_version: str
    knowledge_last_updated: str
    validation_warnings: list[str]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/plan", response_model=PlanResponse)
def generate_plan(request: PlanRequest):
    """Generate a survivorship exercise plan from curated knowledge.

    Pipeline:
    1. Safety gate (deterministic)
    2. FITT baseline (deterministic)
    3. Progression stage assignment (deterministic)
    4. Load curated knowledge objects (from data/knowledge/)
    5. Constrained LLM generation
    6. Post-LLM structural validation
    """
    q = request.questionnaire

    # 1. Safety gate
    logger.info("Running safety gate...")
    safety = run_safety_gate(q)

    # 2. FITT baseline
    logger.info("Generating FITT baseline...")
    fitt = generate_fitt_baseline(q, safety)

    # 3. Progression stage assignment
    logger.info("Determining progression stage...")
    progression_stage = determine_progression_stage(q, safety)
    stage_context = get_stage_context(progression_stage)
    stage_number = STAGE_DESCRIPTIONS[progression_stage]["number"]
    logger.info("Assigned progression stage: %s (Stage %d)", progression_stage.value, stage_number)

    # 3a. Track assignment
    logger.info("Determining training track...")
    track_result = determine_tracks(q, safety, progression_stage)
    logger.info("Assigned track: %s / %s", track_result.primary_track.value, track_result.secondary_emphasis.value)

    # 3b. Identity level (Week 1 for initial plan)
    identity_level = determine_identity_level(week_number=1, safety=safety)
    logger.info("Identity level: %s", identity_level.value)

    # 3c. Adaptation decision (default for initial plan — no prior data)
    adaptation_result = determine_adaptation(stage=progression_stage)
    logger.info("Adaptation decision: %s", adaptation_result.decision.value)

    # 3d. Mental health micro-adjustment (if recovery check-in provided)
    if request.recovery_check_in:
        try:
            check_in = RecoveryCheckIn(**request.recovery_check_in)
            adaptation_result = apply_mental_health_adjustment(adaptation_result, check_in)
            logger.info("Mental health adjustment applied: vol=%.3f, int=%.3f",
                        adaptation_result.volume_modifier, adaptation_result.intensity_modifier)
        except (TypeError, ValueError) as e:
            logger.warning("Invalid recovery check-in data, skipping: %s", e)

    # 3e. Collect age-adaptive notes from safety flags
    age_adaptive_notes = [f for f in safety.safety_flags if "Age " in f and ":" in f]

    # 4. Load curated knowledge objects (no ChromaDB, no embeddings)
    logger.info("Loading curated exercise knowledge...")
    knowledge_objects = load_exercise_knowledge(q, top_k=request.top_k)
    curated_ids_used = [obj.get("exercise_id", "") for obj in knowledge_objects if obj.get("exercise_id")]

    # 5. Build prompt and generate
    logger.info("Generating plan with LLM...")
    user_prompt = build_user_prompt(
        q, safety, fitt, knowledge_objects,
        progression_stage=progression_stage,
        track_result=track_result,
        identity_level=identity_level,
        adaptation_result=adaptation_result,
    )

    try:
        raw_response = generate_plan_text(SYSTEM_PROMPT, user_prompt)
    except Exception as e:
        logger.error("LLM generation failed: %s", e)
        raise HTTPException(status_code=502, detail=f"LLM generation failed: {e}")

    # Parse JSON response
    try:
        # Try to extract JSON from potential markdown wrapping
        json_str = raw_response.strip()
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", json_str)
        if json_match:
            json_str = json_match.group(1).strip()
        plan = json.loads(json_str)
    except json.JSONDecodeError as e:
        logger.error("Failed to parse LLM response as JSON: %s", e)
        logger.debug("Raw response: %s", raw_response[:500])
        # Return a structured fallback with safety info
        plan = {
            "summary": "Plan generation encountered a formatting error. Please try again.",
            "safety_flags": safety.safety_flags,
            "referral_triggers": safety.referral_triggers,
            "disclaimers": safety.required_disclaimers,
            "weekly_plan": [],
            "progression_rules": [],
            "stop_rules": safety.stop_rules,
            "citations": [],
            "raw_response": raw_response[:2000],
        }

    # Merge safety info into plan (ensure it's always present)
    plan.setdefault("safety_flags", [])
    plan["safety_flags"] = list(set(plan["safety_flags"] + safety.safety_flags))
    plan.setdefault("referral_triggers", [])
    plan["referral_triggers"] = list(set(plan["referral_triggers"] + safety.referral_triggers))
    plan.setdefault("disclaimers", [])
    plan["disclaimers"] = list(set(plan.get("disclaimers", []) + safety.required_disclaimers))
    # Enforce mandatory trailing disclaimer
    if MANDATORY_DISCLAIMER not in plan["disclaimers"]:
        plan["disclaimers"].append(MANDATORY_DISCLAIMER)
    plan.setdefault("stop_rules", safety.stop_rules)

    # Build FITT summary for response
    fitt_summary = {
        "aerobic": {
            "frequency": f"{fitt.aerobic_freq_days} days/week",
            "intensity": fitt.aerobic_intensity,
            "duration": f"{fitt.aerobic_duration_min} min",
            "type": fitt.aerobic_type,
        },
        "resistance": {
            "frequency": f"{fitt.resistance_freq_days} days/week",
            "intensity": fitt.resistance_intensity,
            "sets": fitt.resistance_sets,
            "reps": fitt.resistance_reps,
        },
    }

    # 6. Post-LLM structural validation
    logger.info("Running post-LLM validation...")
    all_exercise_ids = get_all_exercise_ids()
    validation = validate_plan(plan, all_exercise_ids, fitt_summary, stage_number=stage_number)
    if validation.errors:
        logger.warning("Plan validation errors: %s", validation.errors)
    if validation.warnings:
        logger.info("Plan validation warnings: %s", validation.warnings)

    # S4 compliance: check for banned marketing phrases in LLM output
    plan_text = json.dumps(plan)
    violations = check_banned_phrases(plan_text)
    if violations:
        logger.warning("S4 banned phrase violations in exercise plan: %s", violations)

    # Knowledge versioning
    kv = get_knowledge_version()

    return PlanResponse(
        plan=plan,
        safety_flags=safety.safety_flags,
        referral_triggers=safety.referral_triggers,
        knowledge_objects_used=len(knowledge_objects),
        curated_object_ids_used=curated_ids_used,
        fitt_baseline=fitt_summary,
        progression_stage=progression_stage.value,
        progression_context=stage_context,
        primary_track=track_result.primary_track.value,
        secondary_emphasis=track_result.secondary_emphasis.value,
        identity_level=identity_level.value,
        adaptation_decision=adaptation_result.decision.value,
        age_adaptive_notes=age_adaptive_notes,
        knowledge_version=kv["knowledge_version"],
        knowledge_last_updated=kv["knowledge_last_updated"],
        validation_warnings=validation.warnings + validation.errors,
    )


# ---------------------------------------------------------------------------
# Nutrition Plan Endpoint
# ---------------------------------------------------------------------------

class WorkoutDaySummary(BaseModel):
    day: str = ""
    focus: str = ""
    estimated_duration_min: int = 30
    intensity: str = "moderate"


class NutritionRequest(BaseModel):
    cancer_types: list[str] = Field(default_factory=list)
    treatment_phase: str = ""
    current_medications: list[str] = Field(default_factory=list)
    current_diet: str = ""
    meals_per_day: int = Field(default=3, ge=1, le=6)
    appetite_level: str = "normal"
    digestive_issues: list[str] = Field(default_factory=list)
    favorite_cuisines: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    dietary_restrictions: list[str] = Field(default_factory=list)
    disliked_foods: list[str] = Field(default_factory=list)
    snack_preferences: list[str] = Field(default_factory=list)
    cooking_skill: str = "intermediate"
    budget_preference: str = "moderate"
    meal_prep_time: str = "30_min"
    workout_schedule: list[WorkoutDaySummary] = Field(default_factory=list)


@app.post("/nutrition-plan")
def generate_nutrition_plan(request: NutritionRequest):
    """Generate a personalized nutrition plan for a cancer survivor.

    Pipeline:
    1. Build nutrition prompt with questionnaire data
    2. LLM generation (no RAG — direct generation with cancer nutrition knowledge)
    3. Parse and return structured JSON
    """
    logger.info("Generating nutrition plan for cancer types: %s", request.cancer_types)

    # Convert workout schedule to dicts for the prompt builder
    workout_schedule = [
        {"day": w.day, "focus": w.focus, "estimated_duration_min": w.estimated_duration_min, "intensity": w.intensity}
        for w in request.workout_schedule
    ]

    user_prompt = build_nutrition_user_prompt(
        cancer_types=request.cancer_types,
        treatment_phase=request.treatment_phase,
        current_medications=request.current_medications,
        current_diet=request.current_diet,
        meals_per_day=request.meals_per_day,
        appetite_level=request.appetite_level,
        digestive_issues=request.digestive_issues,
        favorite_cuisines=request.favorite_cuisines,
        allergies=request.allergies,
        dietary_restrictions=request.dietary_restrictions,
        disliked_foods=request.disliked_foods,
        snack_preferences=request.snack_preferences,
        cooking_skill=request.cooking_skill,
        budget_preference=request.budget_preference,
        meal_prep_time=request.meal_prep_time,
        workout_schedule=workout_schedule,
    )

    try:
        raw_response = generate_plan_text(NUTRITION_SYSTEM_PROMPT, user_prompt)
    except Exception as e:
        logger.error("Nutrition LLM generation failed: %s", e)
        raise HTTPException(status_code=502, detail=f"LLM generation failed: {e}")

    # Parse JSON response
    try:
        json_str = raw_response.strip()
        # Try closed markdown block first
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", json_str)
        if json_match:
            json_str = json_match.group(1).strip()
        else:
            # Handle truncated markdown (opening ``` but no closing ```)
            open_match = re.match(r"```(?:json)?\s*", json_str)
            if open_match:
                json_str = json_str[open_match.end():].strip()
        nutrition_plan = json.loads(json_str)
    except json.JSONDecodeError as e:
        logger.error("Failed to parse nutrition LLM response as JSON: %s", e)
        logger.debug("Raw response (first 500): %s", raw_response[:500])
        logger.debug("Raw response (last 200): %s", raw_response[-200:])
        nutrition_plan = {
            "meal_plan": [],
            "grocery_list": [],
            "snack_suggestions": [],
            "cancer_specific_notes": ["Plan generation encountered a formatting error. Please try again."],
            "hydration_tips": ["Aim for 8+ cups of water per day."],
            "supplement_guidance": ["Consult your oncologist before starting any supplements."],
            "disclaimers": [
                "This meal plan is for informational purposes only and is not a substitute for professional dietary advice.",
                "Consult your oncologist or registered dietitian before making significant dietary changes.",
            ],
        }

    # Ensure required fields exist with defaults
    nutrition_plan.setdefault("meal_plan", [])
    nutrition_plan.setdefault("grocery_list", [])
    nutrition_plan.setdefault("snack_suggestions", [])
    nutrition_plan.setdefault("cancer_specific_notes", [])
    nutrition_plan.setdefault("hydration_tips", [])
    nutrition_plan.setdefault("supplement_guidance", [])
    nutrition_plan.setdefault("medication_timing", [])
    nutrition_plan.setdefault("side_effect_tips", {})
    nutrition_plan.setdefault("disclaimers", [])

    # Always include core disclaimers
    core_disclaimers = [
        MANDATORY_DISCLAIMER,
        "This meal plan is for informational purposes only and is not a substitute for professional dietary advice.",
        "Consult your oncologist or registered dietitian before making significant dietary changes.",
        "Individual nutritional needs vary based on treatment status, medications, and overall health.",
    ]
    existing = set(nutrition_plan["disclaimers"])
    for d in core_disclaimers:
        if d not in existing:
            nutrition_plan["disclaimers"].append(d)

    # S4 compliance: check for banned marketing phrases in LLM output
    nutrition_text = json.dumps(nutrition_plan)
    violations = check_banned_phrases(nutrition_text)
    if violations:
        logger.warning("S4 banned phrase violations in nutrition plan: %s", violations)

    return nutrition_plan


# ---------------------------------------------------------------------------
# Journal Reflection Endpoint
# ---------------------------------------------------------------------------

class JournalReflectRequest(BaseModel):
    prompt: str = ""
    entry_text: str = ""
    tags: list[str] = Field(default_factory=list)
    today_i_need: str | None = Field(default=None, description="Optional tone tag: calm, clarity, encouragement, structure")


@app.post("/journal/reflect")
def journal_reflect(request: JournalReflectRequest):
    """Generate a compassionate AI reflection on a cancer survivor's journal entry."""
    if len(request.entry_text.strip()) < 20:
        raise HTTPException(status_code=400, detail="Entry text must be at least 20 characters.")

    # Self-harm detection — fail-closed: return crisis template WITHOUT calling LLM
    if detect_self_harm(request.entry_text):
        logger.warning("Self-harm pattern detected in journal entry — returning crisis template")
        log_safety_gate_event(
            risk_category="self_harm",
            triggered_rule="self_harm_pattern_match",
            action_taken="crisis_template_returned",
            can_auto_plan=False,
        )
        return {"reflection": CRISIS_RESPONSE_TEMPLATE, "crisis_detected": True}

    logger.info("Generating journal reflection (%d chars)...", len(request.entry_text))

    user_prompt = build_journal_reflection_prompt(
        prompt=request.prompt,
        entry_text=request.entry_text,
        tags=request.tags,
        today_i_need=request.today_i_need,
    )

    try:
        reflection = generate_plan_text(JOURNAL_REFLECTION_SYSTEM_PROMPT, user_prompt)
    except Exception as e:
        logger.error("Journal reflection LLM failed: %s", e)
        raise HTTPException(status_code=502, detail=f"LLM generation failed: {e}")

    # S4 compliance: check for banned marketing phrases in LLM output
    violations = check_banned_phrases(reflection)
    if violations:
        logger.warning("S4 banned phrase violations in journal reflection: %s", violations)

    # Mental health content validation (elevated to ERROR level)
    mh_validation = validate_mental_health_content(reflection)
    if not mh_validation.is_valid:
        logger.warning("Mental health validation errors in reflection: %s", mh_validation.errors)

    # Enforce mandatory trailing disclaimer on journal reflections
    mental_health_disclaimer = MANDATORY_MENTAL_HEALTH_DISCLAIMER
    clean_reflection = reflection.strip()
    if mental_health_disclaimer not in clean_reflection:
        clean_reflection = clean_reflection + "\n\n" + mental_health_disclaimer

    return {"reflection": clean_reflection}
