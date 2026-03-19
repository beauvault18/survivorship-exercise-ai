"""Safety gate and referral trigger logic.

Two-layer model per ACS guidelines:
  1. Universal screening (bone mets, heart/lung disease, balance, fatigue)
  2. Cancer- and treatment-specific adaptations

Sources:
  - ACS: cancer.org/physical-activity-when-you-have-cancer
  - ACS: cancer.org/managing-cancer-related-fatigue
  - ACSM: Effects of Exercise on Health-Related Outcomes in Those with Cancer (2025)
"""

from __future__ import annotations

from survivorship_ai.compliance import log_safety_gate_event
from survivorship_ai.planner.questionnaire import (
    Questionnaire,
    CancerType,
    SurgeryType,
    SymptomSeverity,
)


class SafetyResult:
    """Result of the safety gate check."""

    def __init__(self):
        self.can_auto_plan: bool = True
        self.safety_flags: list[str] = []
        self.referral_triggers: list[str] = []
        self.stop_rules: list[str] = [
            # ACS universal stop rules
            "Stop exercise and seek medical attention if you experience: "
            "chest pain, unusual shortness of breath, dizziness, fainting, "
            "new or sudden severe pain, heart palpitations, or significant swelling.",
            "If any symptom worsens during exercise, stop immediately and rest.",
            "Contact your care team before resuming exercise after any illness or infection.",
            # ACS escalation triggers
            "Seek immediate medical attention for: new or worsening swelling, pain, "
            "dizziness, blurred vision, confusion, falls, or shortness of breath at rest.",
        ]
        self.intensity_cap: str | None = None  # max RPE if restricted
        self.excluded_modalities: list[str] = []
        self.required_disclaimers: list[str] = [
            "This plan is for informational purposes only and does not constitute medical advice.",
            "Consult your oncologist, primary care provider, or qualified exercise professional "
            "before starting or modifying any exercise program.",
            "Listen to your body and adjust intensity based on how you feel each day.",
        ]


def run_safety_gate(q: Questionnaire) -> SafetyResult:
    """Evaluate the questionnaire for safety flags and referral triggers.

    This is a deterministic, rule-based gate that runs BEFORE any LLM generation.
    Implements the ACS two-layer model: universal screening + cancer-specific rules.
    """
    result = SafetyResult()

    # =========================================================================
    # LAYER 1: UNIVERSAL SCREENING (ACS pre-exercise referral triggers)
    # =========================================================================

    # === BONE METASTASES — highest priority ===
    if q.bone_metastases == "yes":
        result.can_auto_plan = False
        result.referral_triggers.append(
            "BONE METASTASES PRESENT: Exercise assessment and prescription should be "
            "performed by a qualified professional (e.g., physical therapist or clinical "
            "exercise physiologist with cancer exercise training). Only low-risk movement "
            "guidance is provided here."
        )
        result.safety_flags.append("Bone metastases reported — auto-planning disabled")
        result.excluded_modalities.extend(["high_impact", "heavy_resistance"])
        if any(loc in q.bone_metastases_locations for loc in ["spine", "pelvis", "femur"]):
            result.safety_flags.append(
                f"High-risk bone metastases locations: {q.bone_metastases_locations}"
            )
    elif q.bone_metastases == "unknown":
        result.safety_flags.append(
            "Bone metastases status unknown — using conservative recommendations. "
            "Recommend confirming status with care team."
        )
        result.intensity_cap = "RPE 3-4"

    # === HEART OR LUNG DISEASE (ACS universal referral trigger) ===
    if q.heart_or_lung_disease:
        result.referral_triggers.append(
            "Heart or lung disease reported: ACS recommends clinical consultation "
            "before starting an exercise program. Obtain medical clearance."
        )
        result.safety_flags.append(
            "Comorbid heart/lung disease: requires medical clearance before exercise. "
            "Use conservative intensity and monitor cardiopulmonary symptoms closely."
        )
        result.intensity_cap = result.intensity_cap or "RPE 3-4"

    # === LYMPHEDEMA ===
    if q.lymphedema_status in ("moderate", "severe"):
        result.safety_flags.append(
            "Moderate/severe lymphedema: gradual resistance progression recommended. "
            "Monitor affected limb for swelling/heaviness. Compression garments "
            "recommended during exercise. Evidence supports that progressive supervised "
            "resistance training does not exacerbate lymphedema (JAMA Network Open)."
        )
        result.stop_rules.append(
            "Stop exercise and consult your lymphedema therapist if you notice "
            "increased swelling, heaviness, or tightness in the affected limb."
        )
    elif q.lymphedema_status in ("at_risk", "mild"):
        result.safety_flags.append(
            "Lymphedema risk or mild lymphedema: structured resistance training "
            "is supported by evidence but should progress gradually. Monitor limb."
        )

    # === SEVERE SYMPTOMS ===
    if q.fatigue == SymptomSeverity.SEVERE:
        result.safety_flags.append(
            "Severe fatigue reported: sessions should be short (10-15 min), "
            "RPE-guided, with permission to skip or shorten as needed. "
            "ACS flags severe fatigue as a pre-exercise referral trigger."
        )
        result.referral_triggers.append(
            "Severe fatigue: ACS recommends clinical assessment before exercise program."
        )
        result.intensity_cap = result.intensity_cap or "RPE 3-4"

    if q.pain == SymptomSeverity.SEVERE:
        result.safety_flags.append(
            "Severe pain reported: avoid aggravating movements, refer to care team "
            "for pain management assessment before progressive exercise."
        )
        result.referral_triggers.append(
            "Severe pain: recommend assessment by care team before starting exercise program."
        )

    if q.neuropathy == SymptomSeverity.SEVERE:
        result.safety_flags.append(
            "Severe peripheral neuropathy: emphasize balance and proprioception training, "
            "use supported/seated exercises, avoid exercises requiring fine grip."
        )
        result.excluded_modalities.append("balance_unsupported")

    if q.balance_issues == SymptomSeverity.SEVERE:
        result.safety_flags.append(
            "Severe balance issues: use seated or supported exercises. "
            "ACS flags unsteadiness as a pre-exercise referral trigger. "
            "Fall risk assessment recommended."
        )
        result.referral_triggers.append(
            "Severe balance issues: recommend physical therapy assessment for fall risk."
        )

    # === CLINICIAN CLEARANCE ===
    if not q.clinician_clearance:
        result.safety_flags.append(
            "No clinician clearance reported: program uses conservative parameters. "
            "Obtaining clearance from your care team is strongly recommended."
        )
        result.required_disclaimers.append(
            "You have not indicated clinician clearance for exercise. "
            "Please discuss this program with your care team before starting."
        )

    # === RECENCY ===
    if q.months_since_treatment_completion < 3:
        result.safety_flags.append(
            "Less than 3 months post-treatment: starting with very gradual progression. "
            "Monitor for delayed treatment effects."
        )
        result.intensity_cap = result.intensity_cap or "RPE 3-4"

    # === CLINICIAN RESTRICTIONS ===
    if q.clinician_restrictions:
        for restriction in q.clinician_restrictions:
            result.safety_flags.append(f"Clinician restriction: {restriction}")

    # =========================================================================
    # LAYER 2: CANCER-SPECIFIC RULES
    # =========================================================================

    _apply_breast_rules(q, result)
    _apply_colorectal_rules(q, result)
    _apply_prostate_rules(q, result)
    _apply_lung_rules(q, result)
    _apply_thyroid_rules(q, result)
    _apply_testicular_rules(q, result)

    # =========================================================================
    # AGE-ADAPTIVE SAFETY ADJUSTMENTS
    # =========================================================================
    _apply_age_adaptations(q, result)

    # S6 compliance: audit log when safety gates trigger
    if not result.can_auto_plan:
        log_safety_gate_event(
            risk_category="auto_plan_blocked",
            triggered_rule="; ".join(result.referral_triggers[:3]),
            action_taken="Blocked automated planning, referral recommended",
            can_auto_plan=False,
        )
    elif result.referral_triggers:
        log_safety_gate_event(
            risk_category="referral_triggered",
            triggered_rule="; ".join(result.referral_triggers[:3]),
            action_taken="Plan generated with referral recommendations",
            can_auto_plan=True,
        )

    return result


def _apply_breast_rules(q: Questionnaire, result: SafetyResult) -> None:
    """Breast cancer-specific safety rules.

    Evidence: Progressive resistance training safe for lymphedema (JAMA Network Open).
    ACSM: strong evidence for aerobic + resistance improving fatigue, QoL, function.
    """
    if CancerType.BREAST not in q.cancer_types:
        return

    # Post-mastectomy range of motion
    if q.surgery_type in (SurgeryType.MASTECTOMY, SurgeryType.LUMPECTOMY):
        result.safety_flags.append(
            "Breast surgery: ensure adequate shoulder/chest range of motion before "
            "progressive upper-body resistance. Adapt loading and ROM based on "
            "surgical history and current symptoms."
        )

    # Lymphedema-specific for breast (arm-side awareness)
    if q.lymphedema_status != "none":
        result.safety_flags.append(
            "Breast cancer lymphedema: evidence supports progressive supervised resistance "
            "training does NOT exacerbate lymphedema. Start light, progress gradually, "
            "use compression garments. Monitor affected arm during and after sessions."
        )

    # Aromatase inhibitor joint symptoms
    if q.on_hormone_therapy:
        result.safety_flags.append(
            "Hormone therapy (aromatase inhibitors): joint pain/stiffness common. "
            "Flexibility work and moderate-intensity exercise may help manage symptoms. "
            "Bone density monitoring recommended — include weight-bearing activity."
        )


def _apply_colorectal_rules(q: Questionnaire, result: SafetyResult) -> None:
    """Colorectal cancer-specific safety rules.

    Evidence: Phase 3 RCT (NEJM 2025) — structured exercise improved DFS (HR ~0.72).
    Note: Higher musculoskeletal AEs in exercise arm — informs safety monitoring.
    """
    if CancerType.COLORECTAL not in q.cancer_types:
        return

    # Ostomy safety
    if q.has_ostomy:
        result.referral_triggers.append(
            "OSTOMY PRESENT: ACS recommends consulting clinical team before starting "
            "exercise program. Avoid heavy straining and activities that risk impact "
            "to the stoma site. Modify core exercises appropriately."
        )
        result.safety_flags.append(
            "Ostomy: avoid direct pressure on stoma, heavy Valsalva, and contact sports. "
            "Supportive belt/garment may be needed during exercise. "
            "Progress core strengthening gradually."
        )
        result.excluded_modalities.append("heavy_valsalva")

    # Post-colectomy considerations
    if q.surgery_type == SurgeryType.COLECTOMY:
        result.safety_flags.append(
            "Post-colectomy: bowel function changes may affect exercise timing and comfort. "
            "Allow adequate time after meals. Monitor for hernia risk at incision sites."
        )

    # NEJM trial safety note
    result.safety_flags.append(
        "Colorectal cancer exercise evidence note: a phase 3 RCT showed structured "
        "exercise improved disease-free survival, but noted higher musculoskeletal "
        "adverse events — monitor for joint/muscle complaints and adjust accordingly."
    )


def _apply_prostate_rules(q: Questionnaire, result: SafetyResult) -> None:
    """Prostate cancer-specific safety rules.

    Evidence: Resistance exercise meta-analysis — improves body composition and
    physical function in men on ADT.
    """
    if CancerType.PROSTATE not in q.cancer_types:
        return

    # ADT-specific (androgen deprivation therapy)
    if q.on_hormone_therapy:
        result.safety_flags.append(
            "Androgen deprivation therapy (ADT): increased risk of sarcopenia, "
            "osteoporosis, metabolic syndrome, and falls. Resistance training "
            "evidence shows improvements in lean body mass, body fat, and physical "
            "function. Include weight-bearing + progressive resistance training. "
            "Bone density monitoring recommended."
        )
        # ADT increases fall risk in older men
        if q.balance_issues != SymptomSeverity.NONE:
            result.safety_flags.append(
                "ADT + balance issues: elevated fall risk. Include balance training "
                "in every session. Consider supported exercises initially."
            )

    # Post-prostatectomy incontinence
    if q.urinary_incontinence != SymptomSeverity.NONE:
        result.safety_flags.append(
            "Urinary incontinence post-prostatectomy: pelvic floor exercises "
            "recommended as part of the program. Avoid heavy Valsalva maneuvers "
            "until continence improves."
        )

    # Older age profile common — sarcopenia/falls risk
    result.safety_flags.append(
        "Prostate cancer survivors: older age profile increases baseline risk "
        "for sarcopenia and falls. Progressive strength and balance training "
        "is clinically meaningful and recommended."
    )


def _apply_lung_rules(q: Questionnaire, result: SafetyResult) -> None:
    """Lung cancer-specific safety rules.

    Evidence: Pulmonary rehab meta-analysis — improvements in lung function,
    exercise capacity (6MWD), and QoL; longer interventions (>=12 weeks) more effective.
    """
    if CancerType.LUNG not in q.cancer_types:
        return

    # Reduced pulmonary reserve
    result.safety_flags.append(
        "Lung cancer survivorship: reduced pulmonary reserve likely. "
        "Graded aerobic conditioning + breathing training + strength recommended. "
        "Longer programs (>=12 weeks) show larger effects per meta-analysis."
    )

    # Dyspnea management
    if q.dyspnea != SymptomSeverity.NONE:
        result.safety_flags.append(
            f"Dyspnea ({q.dyspnea.value}): use modified Borg scale for dyspnea monitoring "
            "in addition to RPE. Include pursed-lip breathing techniques. "
            "Interval training may be better tolerated than continuous aerobic."
        )
        if q.dyspnea == SymptomSeverity.SEVERE:
            result.intensity_cap = result.intensity_cap or "RPE 2-3"
            result.referral_triggers.append(
                "Severe dyspnea: recommend pulmonary function assessment and "
                "supervised pulmonary rehabilitation before independent exercise."
            )

    # Post-surgical lung capacity
    if q.surgery_type in (SurgeryType.LOBECTOMY, SurgeryType.PNEUMONECTOMY,
                          SurgeryType.WEDGE_RESECTION):
        result.safety_flags.append(
            f"Post-{q.surgery_type.value}: reduced lung capacity. "
            "Start with very low intensity and progress based on dyspnea "
            "and SpO2 monitoring if available. Avoid breath-holding exercises."
        )

    # ACS universal trigger applies especially here
    if q.heart_or_lung_disease:
        result.safety_flags.append(
            "Lung cancer + comorbid heart/lung disease: requires close monitoring. "
            "Consider supervised rehabilitation setting initially."
        )

    result.stop_rules.append(
        "Lung cancer specific: stop if SpO2 drops below 88% (if monitoring), "
        "or if dyspnea exceeds 6/10 on modified Borg scale."
    )


def _apply_thyroid_rules(q: Questionnaire, result: SafetyResult) -> None:
    """Thyroid cancer-specific safety rules.

    Evidence: Systematic review — higher PA associated with reduced fatigue;
    home-based aerobic+resistance programs benefit fatigue and QoL.
    """
    if CancerType.THYROID not in q.cancer_types:
        return

    # Fatigue is the primary exercise-relevant concern
    if q.fatigue != SymptomSeverity.NONE:
        result.safety_flags.append(
            f"Thyroid cancer fatigue ({q.fatigue.value}): evidence supports structured "
            "home-based aerobic + resistance programs for fatigue improvement. "
            "Use symptom-based pacing — allow intensity to vary day to day."
        )

    # Post-thyroidectomy
    if q.surgery_type == SurgeryType.THYROIDECTOMY:
        result.safety_flags.append(
            "Post-thyroidectomy: monitor for neck discomfort during exercises "
            "involving cervical spine movement. Avoid heavy overhead pressing "
            "until neck mobility is fully restored."
        )

    # Generally straightforward — apply standard safety gates
    result.safety_flags.append(
        "Thyroid cancer: generally standard aerobic/strength prescription with "
        "symptom-based pacing. Main targets are fatigue management and deconditioning."
    )


def _apply_testicular_rules(q: Questionnaire, result: SafetyResult) -> None:
    """Testicular cancer-specific safety rules.

    Evidence: High cure rate (~95%), but treatment-related late effects include
    cardiovascular disease, metabolic syndrome, peripheral neuropathy (cisplatin),
    and hypogonadism. Exercise is safe and beneficial for these late effects.
    """
    if CancerType.TESTICULAR not in q.cancer_types:
        return

    # Post-RPLND: major abdominal surgery → core restrictions
    if q.had_rplnd:
        result.safety_flags.append(
            "Post-RPLND (retroperitoneal lymph node dissection): major abdominal surgery. "
            "Avoid heavy core loading and Valsalva maneuvers until fully healed. "
            "Progress core strengthening gradually. Monitor for hernia risk at incision site."
        )
        result.excluded_modalities.append("heavy_valsalva")

    # Post-orchiectomy
    if q.surgery_type == SurgeryType.ORCHIECTOMY:
        result.safety_flags.append(
            "Post-orchiectomy: allow adequate surgical recovery before progressive exercise. "
            "Most survivors can return to full activity within 2-4 weeks post-surgery."
        )

    # Testosterone deficiency / hormone therapy
    if q.on_hormone_therapy:
        result.safety_flags.append(
            "Testosterone deficiency (post-orchiectomy or treatment-related): increased risk "
            "of fatigue, muscle loss, reduced bone density, and metabolic syndrome. "
            "Resistance training and weight-bearing exercise are particularly beneficial. "
            "Monitor bone density."
        )

    # Cisplatin-related neuropathy (adds testicular-specific context)
    if q.neuropathy != SymptomSeverity.NONE:
        result.safety_flags.append(
            "Cisplatin-induced peripheral neuropathy: common in testicular cancer survivors. "
            "Include balance and proprioception training. May be persistent — adapt exercises "
            "for reduced sensation in hands/feet."
        )

    # Cardiovascular late effects from platinum-based chemo
    result.safety_flags.append(
        "Testicular cancer survivors: platinum-based chemotherapy increases long-term "
        "cardiovascular disease risk. Regular aerobic exercise is strongly recommended "
        "for cardiovascular health. Monitor for Raynaud's phenomenon during cold-weather exercise."
    )

    # General note — young population
    result.safety_flags.append(
        "Testicular cancer: typically younger survivors who may tolerate faster progression. "
        "However, respect treatment-related late effects and start conservatively."
    )


def _apply_age_adaptations(q: Questionnaire, result: SafetyResult) -> None:
    """Age-adaptive safety adjustments.

    Modulates recovery and progression speed based on age.
    Never caps ambition — only adds safety-relevant guidance.
    Age is optional; if not provided, no age-specific adjustments are made.
    """
    if q.age is None:
        return

    age_notes: list[str] = []

    if q.age >= 70:
        age_notes.append(
            f"Age {q.age}: prioritize cardiovascular monitoring during exercise. "
            "Include adequate recovery days between sessions. "
            "Emphasize seated/supported exercises when appropriate for safety."
        )
        age_notes.append(
            "Sarcopenia risk increases significantly with age — resistance training "
            "is essential. Use controlled tempo and moderate loads."
        )
        result.safety_flags.extend(age_notes)
    elif q.age >= 65:
        age_notes.append(
            f"Age {q.age}: balance training is a priority to reduce fall risk. "
            "Include balance exercises in every session. "
            "Sarcopenia awareness — progressive resistance training recommended."
        )
        result.safety_flags.extend(age_notes)
    elif q.age >= 60:
        age_notes.append(
            f"Age {q.age}: joint-friendly exercise selection recommended. "
            "Extended warm-up and cool-down periods beneficial. "
            "Bone density awareness — include weight-bearing activities."
        )
        result.safety_flags.extend(age_notes)
