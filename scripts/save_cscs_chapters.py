"""Save all 24 CSCS chapter study guide texts to web_content directory."""
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from survivorship_ai.config import DATA_DIR

WEB_DIR = DATA_DIR / "web_content"
WEB_DIR.mkdir(parents=True, exist_ok=True)

CHAPTERS = {}

CHAPTERS["cscs_chapter_01"] = """CSCS Chapter 1: Structure and Function of Body Systems

MUSCULOSKELETAL SYSTEM

Skeletal Organization
The skeleton divides into two regions: the axial skeleton encompasses the skull, vertebral column, ribs, and sternum, while the appendicular skeleton includes shoulder and pelvic girdles plus limb bones. Three joint classifications exist: fibrous, cartilaginous, and synovial types. Movement axes categorize joints as uniaxial, biaxial, or multiaxial. The spine contains 7 cervical, 12 thoracic, 5 lumbar, 5 sacral, and 3-5 coccygeal vertebrae.

Muscle Structure
Skeletal muscles comprise muscle tissue, connective layers, blood vessels, and nerves. Three fibrous connective tissue layers surround muscles: epimysium (outermost), perimysium (between bundles), and endomysium (around individual fibers). A motor unit consists of one motor neuron and all muscle fibers it innervates. The neuromuscular junction (motor end plate) connects muscle fibers to motor neurons.

CONTRACTION MECHANISM

Myosin and Actin create the striated appearance of skeletal muscle. Action potentials trigger calcium release from the sarcoplasmic reticulum into myofibrils, generating muscle tension.

Sliding-Filament Theory: Actin filaments at sarcomere ends move toward myosin, pulling Z-lines toward the center and shortening the muscle fiber.

Contraction Phases:
- Resting Phase: Low calcium concentration limits myosin cross-bridge attachment to actin.
- Excitation-Contraction Coupling: Released calcium binds troponin, shifting tropomyosin to expose myosin binding sites on actin.
- Contraction Phase: ATP hydrolysis powers fiber shortening.
- Recharge Phase: Calcium availability supports continued contraction.
- Relaxation Phase: Stimulation ceases; calcium pumps into the sarcoplasmic reticulum.

Contraction Steps:
1. ATP splitting energizes myosin heads, positioning them for actin binding
2. Phosphate release causes myosin head reshaping and shifting
3. The power stroke pulls actin toward the sarcomere center
4. Fresh ATP binding detaches myosin heads from actin
5. The cycle repeats

NEUROMUSCULAR SYSTEM

Motor Unit Activation: Muscle control precision depends on motor unit fiber density. Fine motor muscles contain one fiber per neuron, while powerful muscles have hundreds per neuron. The all-or-none principle means all fibers in a motor unit contract simultaneously. Tetanus represents maximum force development.

Muscle Fiber Types:
- Type I (Slow-Twitch): Efficient energy utilization, fatigue-resistant, high aerobic capacity, but low rapid force development and anaerobic power.
- Type IIa (Fast-Twitch): Inefficient energy use, easily fatigued, low aerobic supply, but excellent rapid force development and high anaerobic power.
- Type IIx (Fast-Twitch): Similar to Type IIa but demonstrating reduced fatigue resistance.

Motor Unit Recruitment: Force output increases with recruitment of additional motor units. Precise activities recruit few units; powerful movements recruit many.

Force Production Enhancement: Athletes improve force through heavier loading phases optimizing neural recruitment, increased muscle cross-sectional area in active tissues, and explosive multi-joint exercises recruiting fast-twitch fibers.

Proprioception: The nervous system maintains subconscious awareness of body position in space.
- Muscle Spindles: Modified muscle fibers that stretch and deform, activating sensory neurons triggering muscle contraction.
- Golgi Tendon Organs: Located in tendons near the myotendinous junction. Extremely heavy loads trigger GTO discharge.

CARDIOVASCULAR SYSTEM

Heart Structure: Muscular dual-pump organ. Right ventricle pumps blood to lungs; left ventricle supplies the entire body. Four valves: tricuspid, bicuspid (mitral), aortic, and pulmonary.

Conduction System: SA node, AV node, AV bundle, left/right bundle branches, Purkinje fibers.

Blood Vessels: Arteries transport blood from heart. Capillaries exchange oxygen and nutrients. Veins return blood to heart.

Skeletal Muscle Pump: Muscle contractions compress veins with one-way valves, assisting venous return.

RESPIRATORY SYSTEM

Air Distribution: Trachea branches into bronchi and bronchioles, reaching alveoli for gas exchange.
Inspiration: Diaphragm contraction creates thoracic cavity vacuum.
Expiration: Diaphragm relaxation and elastic lung recoil expel air.
Gas Exchange: Oxygen diffuses from alveoli into blood; carbon dioxide travels the opposite route.
"""

CHAPTERS["cscs_chapter_02"] = """CSCS Chapter 2: Biomechanics of Resistance Exercise

THE MUSCULOSKELETAL SYSTEM

Skeletal Musculature: Muscles generate force against objects through movement.
- Agonists: Prime movers responsible for generating movement
- Antagonists: Oppose movement by slowing or stopping it
- Synergists: Indirectly assist prime movers

THE LEVERS OF THE MUSCULOSKELETAL SYSTEM

Mechanical advantage = moment arm of applied force / moment arm of resistive force
- Advantage >1.0: Muscle force is less than resistive force
- Advantage <1.0: Disadvantageous positioning

Three Lever Classes:
- First Class: Muscle force and resistive forces act on opposite sides of the fulcrum (e.g., triceps)
- Second Class: Both forces on same side, muscle through longer moment arm (e.g., calves)
- Third Class: Muscle force through shorter moment arm than resistance (e.g., biceps)

The patella increases mechanical advantage of the quads by keeping the quad tendon farther from the knee's axis of rotation.

ANATOMICAL PLANES

Standard anatomical position: body erect, arms at sides, palms facing forward
- Sagittal Plane: Divides body into left and right sections
- Frontal Plane: Divides body into front and back sections
- Transverse Plane: Divides body into upper and lower halves

HUMAN STRENGTH AND POWER

Core Definitions:
- Strength: The capacity to exert force at a certain speed
- Force: F = Mass x Acceleration (measured in Newtons)
- Power: The rate of work (P = Work / Time, measured in watts)
- Work: W = Force x Displacement (measured in Joules)
- Torque (moment): degree to which force rotates object around fulcrum

Muscle Contraction Types:
- Concentric: Muscle shortens; muscle force exceeds resistance
- Eccentric: Active muscle lengthening; resisting force exceeds contracting force
- Isometric: Muscle length constant; contracting force equals resistance; no movement

BIOMECHANICAL FACTORS IN HUMAN STRENGTH

Neural Control: Muscle force increases with more motor units, larger motor units, and greater firing rates.

Muscle Cross-Sectional Area: Force is related to cross-sectional area, not volume.

Fiber Arrangement: Pennate muscles have fibers aligning obliquely with tendons. Angle of pennation measures fiber orientation.

Muscle Length: Resting length allows maximum cross-bridges and greatest force. Stretched or contracted positions reduce force.

Muscle Contraction Velocity: Nonlinear relationship - force production decreases as contraction velocity increases.

Strength-to-Mass Ratio: Used in sprinting to reflect acceleration ability.

SOURCES OF RESISTANCE

Gravity, Inertia, Friction, Fluid Resistance, Elasticity

JOINT BIOMECHANICS

The Back: Lower back vulnerability requires maintaining proper arch. Valsalva maneuver creates rigid torso compartments. Weightlifting belts increase abdominal pressure.

The Shoulders: Prone to injury. Warm up with light weights, exercise through balanced program, control movement speed.

The Knees: Location between two long levers makes it prone to injury. Minimize reliance on wraps.

Reducing Injury Risk: Warm-up sets, full ROM, address pain immediately, never attempt max loads unprepared.
"""

CHAPTERS["cscs_chapter_03"] = """CSCS Chapter 3: Bioenergetics of Exercise and Training

ATP (adenosine triphosphate) contains high-energy chemical bonds. When ATP hydrolyzes, the terminal phosphate bond breaks, releasing energy and leaving ADP, inorganic phosphate, and hydrogen ions.

BIOLOGICAL ENERGY SYSTEMS

The Phosphagen System
- Provides ATP for short-term, high-intensity activities (0-6 seconds)
- Active at exercise onset regardless of intensity
- Limited ATP storage requires rapid replenishment via creatine kinase
- Complete ATP resynthesis requires 3-5 minutes; complete creatine resynthesis requires 8 minutes

Glycolysis
Breaking down carbohydrates (muscle glycogen or blood glucose) to resynthesize ATP, producing pyruvate.
Formula: Glucose + 2Pi + 2ADP -> 2Lactate + 2ATP + H2O
- One blood glucose yields net 2 ATP
- One muscle glycogen molecule yields net 3 ATP
- Lactate is created from pyruvate via lactate dehydrogenase enzyme
- Lactate does NOT equal lactic acid and does NOT cause fatigue
- Lactate converts to glucose in the liver (Cori Cycle)
- Lactate Threshold: 50-60% VO2max in untrained; 70-80% in trained athletes

The Oxidative (Aerobic) System
Primary ATP source during prolonged, low-intensity exercise using fats and carbohydrates.
- Glucose/Glycogen Oxidation via glycolysis then Krebs Cycle
- Fat Oxidation: Triglycerides break down via hormone-sensitive lipases
- Protein Oxidation: Not the body's primary energy source

Duration and Intensity Patterns:
- 0-6 seconds: phosphagen system only
- 6-30 seconds: phosphagen + glycolysis
- 30 seconds-2 minutes: glycolysis primarily
- 2-3 minutes: glycolysis shifting to oxidative
- 3+ minutes: oxidative system primary

SUBSTRATE DEPLETION AND REPLETION

Phosphagens: Creatine phosphate decreases 50-70% during first 5-30 seconds of high-intensity exercise.
Glycogen: Depletion correlates with exercise intensity. Repletion depends on post-exercise carbohydrate consumption.

OXYGEN UPTAKE AND RECOVERY

EPOC (Excess Post-Exercise Oxygen Consumption): Oxygen uptake above resting values used to restore pre-exercise conditions. Functions: replenish muscle and blood oxygen, resynthesize ATP and creatine phosphate, elevate body temperature.

METABOLIC SPECIFICITY OF TRAINING

Interval Training: Predetermined intervals of exercise and rest prioritize bioenergetic adaptations.
HIIT: Brief, repeated high-intensity bouts with intermittent recovery periods.

Manipulable Variables: Work cycle intensity and duration, recovery cycle intensity and duration, number of work/rest cycles, rest between sets, recovery intensity, exercise mode.
"""

CHAPTERS["cscs_chapter_04"] = """CSCS Chapter 4: Endocrine Responses to Resistance Exercise

Hormones function as chemical messengers synthesized, stored, and released into the bloodstream by endocrine glands. Major endocrine glands include the hypothalamus, pituitary, thyroid, parathyroid, heart, liver, adrenal glands, pancreas, kidneys, testes (males), and ovaries (females).

HORMONAL SIGNALING IN MUSCLE DEVELOPMENT

Anabolic hormones (insulin, testosterone, growth hormone) promote tissue building. Catabolic hormones (cortisol, progesterone) degrade cell proteins.

Receptor sensitivity decreases when physiological functions approach genetic maximums, when resting hormone levels elevate chronically, or when exercise prescription contains errors.

THREE PRIMARY HORMONE CATEGORIES

- Steroid hormones: Diffuse passively through muscle fiber membranes
- Polypeptide hormones: Amino acid chains (like insulin and growth hormone), cannot cross cell membranes
- Amine hormones: Synthesized from tyrosine or tryptophan

PRIMARY ANABOLIC HORMONES

Testosterone: Primary androgen. Drives growth hormone responses, protein synthesis, strength gains, force production, and muscle mass increases. Free testosterone interacts with target tissues; sex hormone binding globulin carries bound testosterone. Women possess 15-20 times less testosterone than men.

Growth Hormone: Secreted by pituitary gland. Interacts with bone, fat cells, skeletal muscle, immune cells, and liver. Short rest intervals produce greater concentrations. Women demonstrate higher baseline levels.

Insulin-Like Growth Factors: Promote protein anabolism. Resistance exercise acutely increases blood concentrations.

ADRENAL HORMONES

Cortisol: Catabolic hormone. Converts amino acids to carbohydrates, increases protein-degrading enzyme levels, inhibits protein synthesis. High-volume, large muscle group exercises with short rest periods produce larger cortisol responses.

Catecholamines: Epinephrine, norepinephrine, and dopamine. Increase force production, blood pressure, energy availability, blood flow, and hormonal secretion.

MANIPULATING HORMONAL RESPONSES

Increasing Testosterone: 2+ years training experience, heavy resistance (85-95% max), shorter rest intervals, higher volume, larger muscle groups.

Increasing Growth Hormone: High intensity (~10 reps or heavy resistance), 1-minute or shorter rest, pre/post workout carbs and protein, three sets per exercise.

Optimizing Adrenal Hormone Responses: Higher training volumes, shorter rest periods, larger muscle groups, frequent variation.
"""

CHAPTERS["cscs_chapter_05"] = """CSCS Chapter 5: Adaptations to Anaerobic Training Programs

PHYSIOLOGICAL ADAPTATIONS TO RESISTANCE TRAINING

Key changes: Increased strength and maximal force production rate, improved vertical jump and anaerobic power, enhanced sprinting speed, increased muscle fiber size, decreased or unchanged capillary density, reduced mitochondrial density, elevated ATP/creatine phosphate/glycogen stores, decreased body fat percentage, increased fat-free mass.

NEURAL ADAPTATIONS

Central Adaptations: Motor cortex activity increases with force development and new movement learning.

Motor Unit Adaptations: Maximum strength and power increase through enhanced recruitment, synchronization, and firing rates.

The Size Principle: Lower threshold units are first recruited and have lower force-producing capability. Lower threshold motor units must be recruited before accessing higher threshold units, except during explosive ballistic movements.

Neuromuscular Reflex Potentiation: Anaerobic training enhances reflex magnitude and force development rate, with EMG studies showing up to 73% strength and power increases.

Cross-education: Unilateral training produces benefits in the untrained contralateral limb.
Bilateral deficits: Untrained individuals produce less force together than the sum of unilateral contractions.
Bilateral facilitation: Trained individuals show increased voluntary activation during bilateral movements.

MUSCULAR ADAPTATIONS

Hypertrophy: Muscle enlargement from increased cross-sectional area.
Hyperplasia: Increased muscle fiber number from longitudinal fiber splitting.

Fiber Type Transitions continuum: I, Ic, IIc, IIac, IIa, IIax, IIx

BONE, CONNECTIVE TISSUE ADAPTATIONS

Weight-bearing forces cause bone bending, stimulating new bone formation. Minimal essential strain threshold initiates new bone formation at approximately one-tenth the force needed to fracture bone.

Tendon changes: Increased collagen fiber diameter, more covalent cross-links, increased collagen fibril numbers, greater packing density. High intensity is necessary; moderate intensities don't change connective tissues.

ENDOCRINE RESPONSES

Acute anabolic hormone responses support performance and adaptation. Hormone receptor upregulation occurs 48-72 hours post-workout. Chronic resting hormonal changes are unlikely.

CARDIOVASCULAR RESPONSES

Acute exercise increases stroke volume, oxygen uptake, cardiac output, heart rate, systolic blood pressure. Resistance training chronically reduces cardiovascular responses to acute exercise.

PERFORMANCE IMPROVEMENTS

Strength: Untrained improve faster than trained. Heavier loads most effectively recruit fibers.
Power: Increases force output velocity and rate of force development.
Body Composition: May increase fat-free mass while reducing body fat.
Motor Performance: Improved running economy, sprint speed, throwing velocity, vertical jump.

OVERTRAINING

Excessive training frequency, volume, and/or intensity producing fatigue, illness, and potential injury. Psychological changes appear before performance decline.

DETRAINING

Performance and adaptation loss following training cessation or significant volume/intensity reductions.
"""

CHAPTERS["cscs_chapter_06"] = """CSCS Chapter 6: Adaptations to Aerobic Endurance Training Programs

ACUTE RESPONSES TO AEROBIC EXERCISE

Cardiovascular Responses:
- Cardiac Output = Stroke Volume x Heart Rate (can reach ~4x resting at max intensity)
- Heart rate increases linearly with exercise intensity
- Systolic blood pressure increases; diastolic decreases during acute aerobic exercise
- Active muscles experience arteriole dilation; other organs undergo constriction

Respiratory Responses:
- Oxygen diffusion increases substantially
- Ventilation increases to maintain alveolar gas concentrations

Gas Transport:
- Hemoglobin carries majority of blood oxygen
- Onset of Blood Lactate: intensity threshold where lactic acid accumulates

CHRONIC ADAPTATIONS

Performance: Increased low-power muscular endurance, no change in muscle strength, no change or decrease in maximal force production rate.

Muscle Fiber Adaptations: Fiber size unchanged or minimally increased, capillary density increases substantially, mitochondrial density increases significantly.

Metabolic: ATP, creatine phosphate, glycogen, and triglyceride stores all increase.

Cardiovascular: Maximum oxygen uptake increases correlate with increased maximum cardiac output.

Common Measurable Adaptations: Increased VO2max, reduced body fat, decreased blood lactate, improved respiratory capacity, enhanced mitochondrial and capillary density, improved enzyme activity.

INDIVIDUAL AND EXTERNAL FACTORS

Altitude: Changes begin above 2,900 feet. Acute responses include increased ventilation, cardiac output, and heart rate. Chronic: increased red blood cell production, hematocrit, viscosity; decreased plasma volume.

Age and Sex: Maximum aerobic power decreases with age. Women's values typically 73-85% of men's values. Physiological training responses show substantial similarity between sexes.

OVERTRAINING SYNDROME

Cardiovascular markers: Higher heart rate. Biochemical: Elevated creatine kinase, depleted glycogen. Endocrine: Altered testosterone-to-cortisol ratio.

Prevention: Appropriate program design prevents most overtraining.

DETRAINING

Training adaptations diminish with inactivity. Tapering reduces volume before competition. Protection: varied exercise types, intensity variation, maintenance programs, active recovery.
"""

CHAPTERS["cscs_chapter_07"] = """CSCS Chapter 7: Age and Sex Related Differences

CHILDREN

Age and Maturation Concepts:
- Chronological age: Development in months and years
- Biological age: Maturation stage based on skeletal age, sexual maturation, physique
- Training age: Duration following formalized resistance training

Strength Development: For boys, peak strength gains occur about 1.2 years following peak height velocity. Peak strength typically appears by age 20 (women) or 20-30 (men).

Body Types: Mesomorphic (muscular), endomorphic (rounder), ectomorphic (taller, slender).

Youth Resistance Training:
- Safe and effective. Strength gains of 30-40% observed in untrained preadolescents.
- Gains primarily through neural adaptations
- Use light loads with gradual 5-10% increases
- 1-3 sets of 6-15 repetitions
- Emphasize skill development, personal success, and enjoyment
- Dynamic warm-ups before; static stretching after

FEMALE ATHLETES

Body Composition: Women typically have more body fat and less muscle than men.
Strength and Power: Women demonstrate approximately two-thirds the absolute strength of men. The quality of muscle is the same for both sexes.

Female Athlete Triad: Relationship between available energy, menstrual function, and bone density. Amenorrhea indicates potential energy deficiency.

ACL Injury Prevention: Females sustain ACL injuries at six times the rate of males. Prevention: year-round conditioning, correct movement mechanics, augmented feedback.

OLDER ADULTS

Age-Related Changes: Bone becomes more fragile after age 30. Muscles lose cross-sectional area, density decreases, intramuscular fat accumulates.

Osteopenia: BMD between -1 and -2.5 SD from young adult mean.
Osteoporosis: BMD lower than -2.4 SD from young adult mean.

Resistance Training Response: Older adults maintain capacity to improve strength and functional ability. Only resistance training provides muscular strength and power improvements; aerobic exercise alone cannot.

Safety Recommendations: Pre-participation screening, 5-10 minute warm-ups, avoid Valsalva maneuver, pain-free ROM, qualified instructors.
"""

CHAPTERS["cscs_chapter_08"] = """CSCS Chapter 8: Psychology of Athletic Preparation and Performance

KEY CONCEPTS

State vs. Trait Anxiety:
- State Anxiety: Actual experience of apprehension and arousal that isn't controlled
- Trait Anxiety: Personality characteristic predisposing perception of threat
- Cognitive Anxiety: Psychological processes and worrisome thoughts
- Somatic Anxiety: Physical symptoms (muscle tension, rapid heartbeat)

Attention and Focus:
- Selective Attention: Ability to suppress task-irrelevant stimuli
- Cue Utilization: Low arousal = poor focus; moderate = optimal; high = focus shifts away from relevant cues
- Attentional Styles: Internal-External, Broad-Narrow

IDEAL PERFORMANCE STATE

Absence of fear, no self-analysis, narrow activity focus, effortlessness, sense of personal control, distorted time/space perception.

MOTIVATION

Intrinsic Motivation: Self-starters motivated by love for sport and desire for competency.
Achievement Motivation: Desire to stay in competition or social comparison.

Reinforcement:
- Positive Reinforcement: Increasing behavior probability by presenting desired consequences
- Negative Reinforcement: Increasing behavior probability by removing aversive consequences
- Coaches should emphasize correct behaviors through positive reinforcement

AROUSAL AND PERFORMANCE

Inverted U Theory: Arousal brings performance to optimal level; further increases reduce performance.
Factors: Skill level (skilled tolerate more variation), task complexity (simple skills tolerate higher arousal), personality, trait anxiety.

Self-Efficacy: Perceived self-confidence regarding a task may be better at predicting execution than both arousal and anxiety.

MENTAL MANAGEMENT

Goal Setting:
- Process Goals: Athletes control directly
- Outcome Goals: Minimal control (e.g., winning)
- Short-Term Goals: Increase completion likelihood
- Long-Term Goals: Provide meaning and direction
- Goals direct attention, increase effort, increase positive reinforcement

Relaxation Techniques:
- Diaphragmatic Breathing: Focuses breathing to clear mind
- Progressive Muscular Relaxation: Alternating tension and relaxation cycles
- Autogenic Training: Attention focus on warmth and heaviness

Mental Imagery: Creating mental experiences of performances.
Systematic Desensitization: Replacing fear responses with relaxation cues.
"""

CHAPTERS["cscs_chapter_09"] = """CSCS Chapter 9: Basic Nutrition Factors in Health

SPORT NUTRITION PROFESSIONALS

Team Physicians: Manage medical care. Sports Dieticians: Registered professionals providing personalized guidance. Sport Nutrition Coaches: Standard training (not registered). Sports Nutritionists: Advanced degrees, research-focused.

DIETARY REFERENCE INTAKES

- RDA: Daily average nutrient requirement for health
- AI: Recommended level when RDA cannot be established
- UL: Maximum daily intake without adverse effects
- EAR: Average daily intake meeting needs of 50% of population

MACRONUTRIENTS: PROTEINS

Provide 4 kcals/gram. 20 amino acids total: 9 essential, 4 nonessential, 7 conditionally essential.

Protein Quality: Higher quality proteins are highly digestible and contain all essential amino acids. All animal proteins and soy are complete proteins.

Athletic Requirements:
- Aerobic endurance athletes: 1.0-1.6 g/kg body weight
- Strength athletes: 1.4-1.7 g/kg
- Combined training: 1.4-1.7 g/kg
- Post-exercise protein increases muscle protein synthesis for two days
- Recommended ratio: 4:1 or 3:1 carbohydrates to protein

MACRONUTRIENTS: CARBOHYDRATES

Primary energy source. Provide ~4 kcals/gram.
- Monosaccharides: glucose, fructose, galactose
- Disaccharides: sucrose, lactose, maltose
- Polysaccharides: starch, fiber, glycogen (~15g per kg body weight)

Glycemic Index: Ranks carbs by digestion speed and blood glucose impact.
Glycemic Load: Considers both GI and portion size. Low GL diets and exercise improve insulin sensitivity.

Athletic Requirements:
- Endurance athletes (90+ min): 8-10 g/kg daily
- Strength/sprint/skill athletes: 5-6 g/kg daily

MACRONUTRIENTS: FATS

Provide ~9 kcals/gram. Types: saturated (no double bonds), monounsaturated (one), polyunsaturated (two+).
Essential Fatty Acids: Body cannot make omega-3 and omega-6.
Functions: Energy storage, organ protection, hormone regulation, fat-soluble vitamin transport (A, D, E, K).
Saturated fats should comprise less than 10% of calorie intake.

HYDRATION AND ELECTROLYTES

Water: 45-70% of total body weight. Average intake: 3.7L/day males, 2.7L/day females.

Dehydration: Loss of 2-3% body weight increases core temps, fatigue, decreases blood pressure, reduces blood flow, increases heart rate, and increases stroke/death risks.

Prevention: Maintain fluid losses below 2% body weight, restore electrolytes, track weight changes (1 pound = ~16 oz fluid loss).

Electrolytes lost in sweat (order): Sodium chloride, potassium, magnesium, calcium.

Hyponatremia: Blood sodium drops to 130 mmol/L or below. Risk from exercising for hours with only water intake.

Alcohol: Reduces muscle protein synthesis - must be avoided after exercise.
"""

CHAPTERS["cscs_chapter_10"] = """CSCS Chapter 10: Nutrition Strategies for Maximizing Performance

PRE-COMPETITION NUTRITION

- Smaller portions closer to competition to prevent GI distress
- Choose familiar foods; avoid sugar alcohols
- Carbohydrates improve exercise exhaustion time, ideally consumed 3+ hours before
- 1 gram carbs per kg body weight for pre-competition meal
- Liquid carbs preferred within one hour of events
- Prehydrate hours before events

Carbohydrate Loading: 3 days high-carb diet with tapered exercise one week pre-competition. 8-10 g/kg increases muscle glycogen 20-40%. More effective in men.

DURING EVENT NUTRITION

- For aerobic activities exceeding 45 minutes
- Prevent water weight loss exceeding 2%
- Sports drinks: 20-30 mEq sodium, 2-5 mEq potassium, 5-10% carbohydrates
- Consume 30-90g different carb types combined hourly during prolonged activity

POST-COMPETITION NUTRITION

Aerobic Events: If recovery <24 hours, consume food/drink immediately. Include protein for muscle tissue breakdown.

Strength/Power: Restore glycogen. 30-100g carbs reduces muscle protein breakdown. Protein increases synthesis post-resistance exercise. Young adults: 20-25g protein; older adults: 40+g. Optimal: 2-3g leucine per dose.

Protein at Mealtime: 20-30g protein per meal, every 3-4 hours.

BODY COMPOSITION STRATEGIES

Energy Expenditure: BMR (65-70%), physical activity (20-30%), thermic effect of food (10-15%).
Cunningham equation: RMR = 550 + 22(LBM) - more athlete-relevant.

Weight Gain: Add 500 calories daily. 1.5-2.0 g/kg protein for lean mass gains.
Weight/Fat Loss: Caloric deficit most important. 1.8-2.7 g/kg protein despite caloric reduction. Muscle loss may comprise larger weight-loss portion.

BMI Classification: Underweight <18.5, Normal 18.5-24.9, Overweight 25.0-29.9, Obesity Class 1: 30.0-34.9, Class 2: 35.0-39.9, Extreme: >=40.

EATING DISORDERS

Anorexia Nervosa: Distorted body image and fear of gaining weight. Subtypes: Restrictors and Binge-eaters/purgers.

Bulimia Nervosa: Large food consumption followed by purging. Normal weight with body dissatisfaction.

Binge Eating Disorder: Repeated uncontrolled eating without purging.

Management: S&C staff should recognize symptoms but defer treatment - not within scope of practice.
"""

CHAPTERS["cscs_chapter_11"] = """CSCS Chapter 11: Performance-Enhancing Substances and Methods

HORMONES

Anabolic Steroids: Manmade testosterone derivatives. Dosing patterns: stacking (multiple drugs), cycling (weeks on/off), pyramiding (doses increase then decrease).

Efficacy: Increased muscle mass, strength, protein synthesis, performance.
Adverse Effects: Cardiovascular (lipid changes, BP increase), endocrine (gynecomastia, reduced sperm, testicular atrophy), dermatological (acne, baldness), hepatic (liver damage, tumor risk), musculoskeletal (premature plate closure, tendon tear risk), psychological (mania, depression, aggression).

Human Growth Hormone: No studies demonstrating efficacy in athletes. Risk for acromegaly.

Erythropoietin (EPO): Increases hematocrit and hemoglobin. Risks: blood clotting, elevated BP, impaired thermoregulation.

DIETARY SUPPLEMENTS

Essential Amino Acids: May enhance muscle protein synthesis. Leucine: primary regulator via Akt/mTOR pathways.

Beta-Hydroxy-Beta-Methylbutyrate (HMB): Stimulates protein synthesis, decreases breakdown. Effective for reducing lean muscle loss during catabolic states.

Creatine: Rapidly rephosphorylates ADP. Increases muscle creatine content ~20%. Increases maximum strength, power, and lean body mass. Safe and inexpensive. Does not enhance dehydration or cramping risk.

Caffeine: Ergogenic at 3-9 mg/kg before exercise. Increases time to exhaustion, decreases perceived exertion, improves alertness. No benefit above 9 mg/kg. Physically addictive. Does not cause harmful fluid imbalances during exercise.

Key Principle: Sound training principles and adequate nutrition should be prioritized before any supplementation.
"""

CHAPTERS["cscs_chapter_12"] = """CSCS Chapter 12: Principles of Test Selection and Administration

TEST QUALITY EVALUATIONS

Validity Types:
- Construct Validity: Test represents the underlying skill
- Face Validity: Appearance of what test measures
- Content Validity: Expert assessment of appropriate coverage
- Criterion-Referenced Validity: Correlation with other ability measures
- Concurrent Validity: Alignment with accepted tests
- Convergent Validity: High positive correlation with recognized construct measures
- Predictive Validity: Correspondence with future performance
- Discriminant Validity: Distinction between different constructs

Reliability: Consistency and repeatability across multiple administrations.
Sources of Error: Intrasubject variability, lack of interrater reliability, equipment failures.

TEST SELECTION FACTORS

Energy System Considerations: Match tests to sport-specific metabolic demands.
Biomechanical Specificity: Tests should resemble actual sport movements.
Athlete Status: Consider experience, training background, current conditioning.
Environmental Variables: Heat/humidity impair aerobic testing. Altitude affects aerobic but not strength/power.

TEST ADMINISTRATION

Rest Intervals:
- 2-3 minutes for non-maximal attempts
- 3-5 minutes for near-maximal efforts
- Minimum 5 minutes between test batteries

Test Sequence:
1. Nonfatiguing tests
2. Agility tests
3. Maximum power and strength tests
4. Sprint tests
5. Local muscular endurance tests
6. Fatiguing anaerobic capacity tests
7. Aerobic capacity tests

Pre-Test Preparation: Announce dates/times in advance, practice sessions, clear instructions, demonstrations, supervised warm-up, share scores, supervised cool-down.
"""

CHAPTERS["cscs_chapter_13"] = """CSCS Chapter 13: Administration, Scoring, and Interpretation of Selected Tests

MEASURING ATHLETIC PERFORMANCE PARAMETERS

- Maximum Muscular Strength: Force a muscle group can exert in one max effort
- Anaerobic/Maximum Muscular Power: Capacity to generate high force at rapid contraction speeds
- Anaerobic Capacity: Max energy production rate by phosphagen and lactic acid systems
- Local Muscular Endurance: Ability to sustain repeated submax contractions
- Aerobic Capacity: Maximum energy production through oxidation (VO2max)
- Agility: Ability to decelerate, accelerate, and change directions
- Speed: Distance covered per unit of time
- Flexibility: Range of motion at a joint
- Body Composition: Ratio of fat mass to lean tissue mass

PERFORMANCE TESTS

Vertical Jump: Record three best trials to nearest half-inch.
Static Vertical Jump: Countermovement eliminated, hold squat 2-3 seconds before jumping.
Reactive Strength Index: Jump height / Contact time. Best of three trials.
Margaria-Kalamen Test: P = (w x h) / t (weight in newtons, height in meters, time in seconds).
300 Yard Shuttle: Sprint 25 yards x 6 round trips. Average of two trials.
T-Test: Sprint, shuffle left, shuffle right, shuffle left, run backward.
Pro Agility Test: Sprint 5 yards left, 10 yards right, 5 yards to start.
Hexagon Test: Two-leg hops over each side of 24-inch hexagon, 3 times clockwise.

Yo-Yo Intermittent Recovery Test: 20-meter shuttles at progressive speeds with 10-second recovery. IRT1 begins at 10 km/hr; IRT2 at 13 km/hr.

Sit and Reach Test: Shoeless, legs extended, feet 12 inches apart, heels at 15-inch mark. Three best trials to nearest quarter-inch.

Overhead Squat Assessment: Dowel held overhead, squat until hip crease below knee. Pass/fail scoring.

BODY COMPOSITION

Skinfold sites: Chest, thigh, abdomen, triceps, suprailium, midaxilla, subscapular, calf.
- Measure on dry skin before exercise
- Pinch firmly, place calipers perpendicular
- Read 1-2 seconds after release
- Record to nearest 0.5mm

STATISTICS

Central Tendency: Mean, Median, Mode
Variability: Range, Standard Deviation
Percentile Rank: Percentage scoring below a specific athlete
"""

CHAPTERS["cscs_chapter_14"] = """CSCS Chapter 14: Warm-Up and Flexibility Training

WARM-UP BENEFITS

- Faster muscle contractions and relaxations
- Enhanced rate of force development and reaction time
- Improved strength and power output
- Reduced muscular viscous resistance
- Better oxygen delivery via Bohr effect
- Increased blood flow to active muscles
- Enhanced metabolic reactions
- Improved psychological readiness

WARM-UP COMPONENTS

General Warm-Up: 5-10 minutes low-intensity activity (jumping, skipping)
Specific Warm-Up: 10-20 minutes sport-specific movements
Complete warm-up 15 minutes before subsequent activity

RAMP Protocol (Raise, Activate, Mobilize, Potentiate):
- Raise: Elevate body temperature, heart rate, respiration, blood flow
- Activate/Mobilize: Dynamic stretching and mobility work
- Potentiate: Sport-specific activities progressing to required intensity

FLEXIBILITY

Static Flexibility: ROM during passive movements
Dynamic Flexibility: ROM during active movements

Factors: Joint structure, age/sex (females more flexible; decreases with age), muscle/connective tissue properties, stretch tolerance, neural control, resistance training (full-range preserves ROM), muscle bulk, activity level.

PROPRIOCEPTORS AND STRETCHING

Stretch Reflex: Muscle spindle activation during rapid stretching - should be avoided.
Autogenic Inhibition: Active contraction followed by passive stretch of same muscle.
Reciprocal Inhibition: Passive stretching while contracting opposing muscle.
Both mechanisms activate Golgi tendon organs, causing muscle relaxation.

TYPES OF STRETCHING

Static Stretch: Slow, constant stretch with 15-30 second hold at end range.
Ballistic Stretch: Active bouncing without holding end position.
Dynamic Stretch: Sport-specific functional movements through available range. 5-10 reps per movement.

PNF Stretching:
- Hold Relax: 10s passive pre-stretch, 6s hold, 30s passive stretch
- Contract Relax: 10s passive pre-stretch, full-range concentric, 30s passive stretch
- Hold Relax with Agonist Contraction: Most effective PNF method

Static Stretching Precautions: Reduce intensity with pain/radiating symptoms. Caution with hypermobile joints. Maintain active stabilizing muscles.
"""

CHAPTERS["cscs_chapter_15"] = """CSCS Chapter 15: Exercise Technique for Free Weight and Machine Exercises

HAND GRIP TYPES

- Pronated Grip: Palms face down, knuckles face up
- Supinated Grip: Palms face up, knuckles face down
- Neutral Grip: Knuckles to sides (handshake position)
- Alternated Grip: One hand pronated, one supinated
- Hook Grip: Pronated with thumb tucked under index and middle fingers
- Closed Grip: Thumb wraps over bar
- False Grip: Thumb does not wrap over bar

STABLE BODY POSITIONING

Five-point contact position (bench exercises):
1. Head firmly on bench
2. Shoulder/upper back even and firm on bench
3. Buttocks even on bench/seat
4. Right foot contacting floor
5. Left foot contacting floor

Standing exercises: Feet wider than hip-width; heels and forefeet maintain floor contact.
Machine exercises: Adjust seat and pads to align joints with machine axes.

RANGE OF MOTION AND SPEED

Full ROM gives maximum value to an exercise and improves flexibility. Controlled, slower movements for full range; faster movements suit power-based training.

BREATHING TECHNIQUES

Exhale during sticking points (transition between eccentric and concentric). Inhale during less demanding portions.

Valsalva Maneuver: Expiring against closed glottis while contracting abdominal and rib cage muscles. Creates rigid compartments maintaining spinal lordosis and erect posture. For experienced lifters during structural exercises.

WEIGHT BELTS

Used during exercises loading lower back and near-maximal/maximal sets. Unnecessary for movements not stressing lower back.

SPOTTING

Spotters prevent injuries and assist with forced repetitions. Use alternated grip narrower than athlete's grip for bar exercises. For dumbbells: position close, spot on dumbbells not arms. Never spot power exercises. Establish verbal signals beforehand.
"""

CHAPTERS["cscs_chapter_16"] = """CSCS Chapter 16: Exercise Technique for Alternative Modes and Nontraditional Implement Training

BODYWEIGHT TRAINING

Common Exercises: Push-ups, pull-ups, chin-ups, sit-ups, squat thrusts, calisthenics, gymnastics, yoga.
Limitations: Load restricted by bodyweight, minimal absolute strength development, higher reps shift toward endurance.
Benefits: Anthropometrically specific, closed-chain movements, develops relative strength, improves body control, cost-effective.

CORE STABILITY AND BALANCE

The core encompasses the lumbopelvic region including axial skeleton and proximal soft tissue.
- Machines provide better stability for targeted muscles
- Free weights demonstrate superior stabilizer muscle activation (~30% more with free-weight squats vs Smith machine)
- Excessive instability reduces force production and power output
- Instability devices: physio balls, balance boards, wobble boards, foam
- Olympic lifting provides superior core stability and athletic performance

VARIABLE RESISTANCE TRAINING

Chain Supplemented Exercises: Calculate average chain resistance (bottom + top weights / 2). Subtract from target load for barbell weight.

Resistance Bands: Tension = stiffness x deformation (Hooke's Law). Band hierarchy (low to high): yellow, red, blue, green, black. Maximum tension at movement top.

NON-TRADITIONAL IMPLEMENTS

Tire Flipping:
- Tire height should not exceed athlete height
- Three techniques: Sumo style, backlift, shoulder-to-tire
- Two spotters on opposite sides

Farmer's Walk: Transport loads at sides while walking. Develops anaerobic endurance, grip strength, spinal endurance.

Kettlebell Training:
- Swing is most common movement
- Inferior cardiovascular benefits vs treadmill
- Increased muscular strength gains lower than traditional weightlifting
- Serves as general preparation for conventional resistance training

Unilateral Training: Step-ups, single-leg squats, lunges reduce bilateral asymmetries.
"""

CHAPTERS["cscs_chapter_17"] = """CSCS Chapter 17: Program Design for Resistance Training

PRINCIPLES OF EXERCISE PRESCRIPTION

- Specificity: Adaptations occur based on imposed demands (SAID Principle)
- Overload: Applying greater intensity than habitual training
- Progression: Systematically increasing difficulty

STEP 1: NEEDS ANALYSIS

Sport Evaluation: Movement analysis, physiological analysis, injury analysis.
Athlete Assessment: Training status, physical testing, strengths/weaknesses.
Primary Training Goal: Focus on one outcome per season (offseason, preseason, in-season, postseason).

STEP 2: EXERCISE SELECTION

Core Exercises: Engage large muscle areas, 2+ major joints, prioritized.
Assistance Exercises: Target small muscles, single joint, lower priority.
Structural Exercises: Load the spine directly or indirectly.
Power Exercises: Structural exercises executed with maximum velocity.

Selection Criteria: Sport specificity, muscle balance, recovery exercises, technical proficiency, equipment/time constraints.

STEP 3: TRAINING FREQUENCY

By Training Status: Beginners 2-3/week, Intermediate 3-4/week, Advanced 4-7/week.
By Season: Offseason 4-6, Preseason 3-4, In-Season 1-3, Postseason 0-3.

STEP 4: EXERCISE ORDER

Power -> Core -> Assistance sequence. Alternatives: Upper/lower alternation, push/pull alternation, circuit training, supersets, compound sets.

STEP 5: TRAINING LOAD AND REPETITIONS

Repetition Maximum Continuum:
- Strength: <6 reps, >85% 1RM
- Power (Single): 1-2 reps, 80-90% 1RM
- Power (Multiple): 3-5 reps, 75-85% 1RM
- Hypertrophy: 6-12 reps, 67-85% 1RM
- Muscular Endurance: >12 reps, <67% 1RM

2 for 2 Rule: When athlete completes 2+ additional reps beyond goal in final set across 2 consecutive workouts, increase weight.

Progression Increments (less trained): Upper body +2-5 lbs, Lower body +5-10 lbs.
Progression Increments (more trained): Upper body +5-10+ lbs, Lower body +10-15+ lbs.

STEP 6: VOLUME

Strength: <6 reps, 2-6 sets
Power (single): 1-2 reps, 3-5 sets
Power (multiple): 3-5 reps, 3-5 sets
Hypertrophy: 6-12 reps, 3-6 sets; 3+ exercises per muscle group
Muscular Endurance: >12 reps, 2-3 sets

STEP 7: REST PERIODS

Strength: 2-5 minutes
Power: 2-5 minutes
Hypertrophy: 30-90 seconds
Muscular Endurance: <30 seconds
"""

CHAPTERS["cscs_chapter_18"] = """CSCS Chapter 18: Program Design for Plyometric Training

PLYOMETRIC MECHANICS AND PHYSIOLOGY

Muscles and tendons store elastic energy during rapid stretching. When muscles contract concentrically afterward, stored energy releases and contributes to total force output.

Key Components:
- Series Elastic Component (SEC): Stretches and stores energy to amplify force
- Contractile Component (CC): Primary force generator
- Parallel Elastic Component (PEC): Generates passive force from unstimulated stretch

Neurophysiological Model: Stretch reflex potentiates concentric action. Muscle spindles stimulate reflex via Type Ia nerves.

STRETCH-SHORTENING CYCLE (SSC)

Three phases:
1. Eccentric Phase: Agonist muscle stretches
2. Amortization Phase: Brief transition (no movement)
3. Concentric Phase: Agonist shortens and produces force

Fast stretch rates enhance recruitment and SSC effectiveness.

PROGRAM DESIGN

Intensity: Reflects stress on muscles, connective tissue, and joints. Volume decreases as intensity increases.

Frequency: 2-4 workouts weekly with 2-3 days between sessions.

Volume (ground contacts per session):
- Beginner: 80-100
- Intermediate: 100-120
- Advanced: 120-140

Duration: 6-10 weeks; vertical jump improvements appear within 4 weeks.
Depth jumping: 5-10 seconds between reps; 2-3 minutes between sets.

SAFETY REQUIREMENTS

Strength: 1.5x bodyweight squat recommended.
Balance: Stand on one leg 30 seconds; single-leg half squat 30 seconds.
Weight: Athletes >220 lbs avoid depth jumps >18 inches.
Surfaces: Shock-absorbing (grass, suspended floors, rubber mats).
Space: 30+ meters for bounding; ceiling height 3-4 meters minimum.
Boxes: Sturdy, non-slip tops, 6-42 inches; landing areas 18x24 inches minimum.
Depth jumping heights: 16-42 inches (average 30-32 inches).

AGE CONSIDERATIONS

Adolescents: Progress simple to complex, emphasize neuromuscular control, minimum 2-3 day recovery, supervision essential.
Masters: 5 or fewer low-to-moderate exercises, fewer contacts, 3-4 day recovery.
"""

CHAPTERS["cscs_chapter_19"] = """CSCS Chapter 19: Program Design for Speed, Agility, and Speed Endurance

KEY DEFINITIONS

Speed: Capacity to reach elevated movement velocity through skill development.
Change of Direction Ability: Capacity to alter direction, velocity, or mode intentionally.
Agility: Skill to modify direction, velocity, or mode in reaction to external stimulus.

BIOMECHANICAL FOUNDATIONS

Rate of Force Development (RFD): Maximum force generation within minimal timeframe.
Impulse = Force x Time
Ground contact time during stance phase directly influences force production.
Momentum = Mass x Velocity

Sprint velocity = Stride frequency x Stride length.
Rapid force production differentiates elite from novice sprinters, with vertical ground force most influential.

SPRINTING PHASES

1. Start phase
2. Acceleration phase
3. Maximum velocity phase

Stance phase: eccentric braking and concentric propulsion.
Flight phase: swing leg recovery and ground preparation.

CHANGE OF DIRECTION FACTORS

Physical: Ground contact time, reactive force, muscle mass, reduced body fat, lower center of mass, greater hip extension velocity, enhanced braking impulse, increased knee flexion, reduced trunk angular displacement.

Perceptual-Cognitive: Visual scanning, anticipation, pattern recognition, decision-making, reaction time.

SPEED DEVELOPMENT METHODS

Sprinting: Maximum velocity sprinting produces optimal improvements.
Strength Training: Force production directly influences sprinting speed.
Mobility Work: Soft tissue manipulation increasingly incorporated.

AGILITY DEVELOPMENT

Strength Focus: Relative strength and speed-strength across force-velocity spectrum.
Directional Change Drills: Progress based on intensity and difficulty.
Perceptual-Cognitive Drills: Anticipation accuracy and decision-making speed.

PROGRAM DESIGN AND MONITORING

Sprint Assessment: Maximum-effort over standardized distances.
Variables: Ground contact time, step/stride length, flight time, stride angle, speed, acceleration.
Agility Variables: Change of direction deficit, ground contact time, entry/exit velocity, decision-making time.
"""

CHAPTERS["cscs_chapter_20"] = """CSCS Chapter 20: Program Design for Aerobic Endurance Training

KEY PERFORMANCE FACTORS

Maximal Aerobic Capacity (VO2max): Strong correlation with event performance.
Lactate Threshold: Point where blood lactate rises above resting levels. Athletes with similar VO2max differ based on lactate threshold.
Exercise Economy: Energy expenditure at specified velocities. Improvements enhance aerobic power and lactate threshold.

PROGRAM DESIGN VARIABLES

Exercise Selection: Sport-specific training produces superior adaptations.

Training Frequency: Determined by duration, intensity, training status, and competitive season.

Intensity Methods:
- Heart rate calculations (Karvonen formula or percent maximum)
- Rating of Perceived Exertion (Borg scale)
- Metabolic equivalents (METs): 1 MET = 3.5 mL/kg/min O2

Duration: Inverse relationship with intensity.
Progression: Increase frequency, intensity, or duration no more than 10% weekly.

TRAINING PROGRAM TYPES

Long, Slow Distance: Extended duration at ~70% VO2max. Develops lactate clearance and slow-twitch recruitment.

Pace/Tempo Training: At or above competition threshold. Enhances running economy and lactate threshold.

Interval Training: Near VO2max efforts, 3-5 minutes with 1:1 work-to-rest. Increases aerobic capacity and anaerobic metabolism.

High Intensity Interval Training: Supramaximal efforts (30-90 seconds) with 1:5 work-to-rest. Improves running economy and anaerobic power.

Fartlek Training: Unstructured combination of easy and fast-paced efforts.

SEASONAL PROGRAMMING

Off-Season: Progressive intensity increases, extended durations at lower intensities.
Preseason: Emphasis on intensity, modest duration reductions.
In-Season: Low intensity, shorter sessions near competition.
Post-Season: Recovery-focused while maintaining fitness.

SPECIAL CONSIDERATIONS

Cross-Training: Maintains fitness during injury recovery.
Detraining: Adaptation losses from reduced training.
Tapering: Systematic reductions in duration and intensity.
Supplemental Resistance Training: Enhanced short-term performance, faster injury recovery, prevention of overuse injuries.
Altitude: Performance decreases above 700 meters; 12-14 days for acclimation; "live high, train low" strategy.
"""

CHAPTERS["cscs_chapter_21"] = """CSCS Chapter 21: Periodization

GENERAL ADAPTATION SYNDROME (GAS)

Three stages:
1. Alarm phase: Soreness, stiffness, temporary performance decreases
2. Resistance phase: Biochemical, structural, and mechanical adaptations
3. Exhaustion phase: Fatigue returns, adaptive capacity diminishes

Stimulus-Fatigue-Recovery-Adaptation Theory: Training workload influences fatigue accumulation and recovery duration. Complete recovery isn't always necessary before subsequent sessions.

Fitness-Fatigue Paradigm: Each session produces both fitness and fatigue aftereffects. Fatigue dissipates faster than fitness gains, allowing overall improvement.

PERIODIZATION CYCLE HIERARCHY

- Multiyear: 2-4 years (long-term development)
- Annual plan: 1 year (multiple macrocycles)
- Macrocycle: Several months-1 year (prep, competitive, transition)
- Mesocycle: 2-6 weeks (typically 4 weeks)
- Microcycle: Days-2 weeks (usually 1 week)
- Training day and session

FOUR TRADITIONAL PERIODS

Preparatory Period (no competition):
- Hypertrophy/Endurance Phase: 50-75% 1RM, 3-6 sets of 8-20 reps
- Basic Strength Phase: 80-95% 1RM, 2-6 sets of 2-6 reps

First Transition Period:
- Strength/Power Phase: 30-95% 1RM, 2-5 sets of 2-5 reps

Competition Period:
- Peak Phase: 50% to >93% 1RM, 1-3 sets of 1-3 reps
- Maintenance Phase: 85-93% 1RM, 2-5 sets of 3-6 reps

Second Transition Period (Active Rest): Maximum 4 weeks. Recreational movement, injury rehabilitation, mental and physical recovery.

SPORT SEASONS

Off-Season: Prep period until ~6 weeks before first competition.
Preseason: Late prep stages, emphasis on strength and power.
In-Season: All competitive contests.
Postseason: Active recovery before next off-season.

PERIODIZATION MODELS

Linear Periodization: Traditional approach with gradual mesocycle progression and progressive intensity increases.

Undulating/Nonlinear Periodization: Significant load and volume fluctuations allowing varied stimuli within shorter timeframes.
"""

CHAPTERS["cscs_chapter_22"] = """CSCS Chapter 22: Rehabilitation and Reconditioning Strategies

SPORTS MEDICINE TEAM

Team Physician, Athletic Trainer (ATC), Physical Therapist, Strength & Conditioning Professional (CSCS), Exercise Physiologist, Nutritionist/Registered Dietician, Psychologist/Psychiatrist.

CORE REHABILITATION PRINCIPLES

- Healing tissues require protection from excessive stress
- Athletes must meet criteria before advancing phases
- Programs rely on evidence-based research
- Collaborative team approach

INJURY CLASSIFICATION

Macrotrauma (Acute):
- Bone: Fractures, contusions
- Joint: Dislocations/subluxations
- Ligament Sprains: 1st degree (partial, stable), 2nd degree (partial, minor instability), 3rd degree (complete, full instability)
- Musculotendinous: 1st (partial, strong painful), 2nd (partial, weak painful), 3rd (complete, weak painless)

Microtrauma (Overuse): Stress fractures, tendinitis.

TISSUE HEALING PHASES

Inflammation Phase (2-3 days): Pain, swelling, redness, decreased collagen, increased inflammatory cells.

Fibroblastic Repair Phase (starts day 2, lasts ~2 months): Collagen fiber production, reduced organization. Goal: Prevent atrophy. Submax isometric and isokinetic exercise.

Maturation Remodeling Phase (months to years): Proper collagen alignment, increased tissue strength, shift to Type I collagen. Progressive loading improves alignment and hypertrophy. Sport-specific exercises.

KINETIC CHAIN EXERCISES

Closed Kinetic Chain: Terminal joints meet resistance (squats, push-ups).
Open Kinetic Chain: Terminal joint moves freely (seated knee extensions).

DAPRE SYSTEM

Set 1: 10 reps at 50% 1RM
Set 2: 6 reps at 75% 1RM
Set 3: Maximum reps at estimated 100% 1RM
Set 4: Adjusted resistance based on Set 3 performance

INJURY RISK FACTORS

Previous Injury: Greatest reinjury risk.
Performance Asymmetry: Side-to-side differences <10% generally acceptable.
Upper Body: Decreased shoulder strength, scapular dyskinesis, reduced ROM.
Lower Body: Decreased strength, jumping control, balance.
"""

CHAPTERS["cscs_chapter_23"] = """CSCS Chapter 23: Facility Design, Layout, and Organization

FOUR PHASES OF FACILITY DESIGN

Predesign Phase (25% of project time, ~6 months): Establish committee, conduct needs analysis, feasibility studies.

Design Phase (10-12%, ~3 months): Collaborate with architects, equipment specifications, user-friendly layout, universal access.

Construction Phase (50%, ~12 months): Execute plans, monitor deadlines.

Preoperation Phase (15%, 3-4 months): Staffing, operational launch preparation.

FACILITY SPECIFICATIONS

Environmental Controls:
- Temperature: 68-78 degrees Fahrenheit
- Humidity: Below 60%
- Air exchange: 8-12 times per hour (~2-4 fans per 1,200 sq ft)
- Lighting: 50-100 lumens
- Ceiling height: 12-14 feet clearance
- Sound: Below 90 decibels

Flooring: Carpet or rubberized for standard areas; indoor turf for plyometrics/agility.

Mirrors: Minimum 6 inches from equipment, 20 inches off floor.

EQUIPMENT ARRANGEMENT

Spacing Requirements:
- Dumbbells and barbells: minimum 36 inches between units
- Walking space around racks: 36 inches minimum
- Circuit training machines: 24-36 inches apart
- Equipment to mirrors: 6 inches minimum

Traffic Flow:
- 2-3 main walkways, 36 inches wide
- Circuit training walkways: 4-7 feet wide

Space Allocations:
- Dynamic warm-up: 49 sq ft
- Stair machines/bikes: 24 sq ft
- Treadmills: 45 sq ft
- Rowing: 40 sq ft
- Weightlifting platforms: 3-4 feet apart, bolted down

Equipment Zones: Stretching/warm-up, agility/plyometrics, resistance machines, aerobic training, free weights.
"""

CHAPTERS["cscs_chapter_24"] = """CSCS Chapter 24: Facility Policies, Procedures, and Legal Issues

MISSION STATEMENT AND PROGRAM NEEDS

Components: Target clientele, services provided, unique value proposition.
Program goals represent broad outcomes; objectives provide specific means.

ORGANIZATIONAL STRUCTURE

Director: Overall program management, administration, equipment purchasing, policy development, staff training.
Staff: Must maintain CSCS or equivalent certification. Assistants need first aid, CPR, AED certifications.

LEGAL TERMINOLOGY

Informed Consent: Process explaining procedures with emphasis on associated risks and benefits.
Standard of Care: Actions reasonable people take in similar circumstances.
Negligence: Failure to uphold standard of care. Requires: duty, breach of duty, proximate cause, damages.
Assumption of Risk: Acknowledgment that activity carries danger and acceptance of risks.

PREPARTICIPATION SCREENING

All participants require health screening and clearance before participation. S&C professionals cannot diagnose health conditions (scope of practice limitation).

RECORD KEEPING

Essential: Maintenance records, safety procedures, injury reports, professional guidelines, staff credentials, waivers, informed consent, risk assumption forms, equipment warranties.
Injury forms must be kept as long as possible for potential litigation.

STAFF-TO-ATHLETE RATIOS

- Junior high: 1 to 10
- High school: 1 to 15
- College: 1 to 20

Supervision issues were used in 80% of court cases of athlete injuries.

SUPPLEMENTS AND BANNED SUBSTANCES

S&C professionals must not prescribe, recommend, or provide illegal, prohibited, or harmful drugs, controlled substances, or supplements to athletes.

EMERGENCY ACTION PLAN

Components: EMS procedures, emergency contacts, facility address, telephone locations, exit locations, designated injury personnel, ambulance access routes, emergency equipment locations.

Emergency Personnel: All involved in practices and S&C must maintain current first aid, CPR, AED certifications.

Four Primary Roles:
1. First responder providing immediate care
2. Personnel retrieving emergency equipment
3. EMS activation personnel
4. Individual contacting designated parties

DISCIPLINE PROTOCOL

1st offense: Verbal warning
2nd: Facility dismissal
3rd: One-week dismissal
4th: Year-long dismissal
5th: Permanent dismissal
"""

# Write all chapters
for doc_id, text in CHAPTERS.items():
    path = WEB_DIR / f"{doc_id}.txt"
    path.write_text(text.strip(), encoding="utf-8")
    size = len(text.strip())
    print(f"  {doc_id}: {size:,} chars")

print(f"\nSaved {len(CHAPTERS)} chapters to {WEB_DIR}")
