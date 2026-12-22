"""
workout.py — choose your split: 6-day PPL or 4-day Upper/Lower
Machine-biased, 5-week RPE meso + 2-phase deload. Optional standalone
re-entry deload into either split.

Splits (rotation — train when you can, it's an index not a weekday):
  ppl6 : Push 1 → Pull 1 → Legs 1 → Push 2 → Pull 2 → Legs 2   (week = 6 sessions)
  ul4  : Upper A → Lower A → Upper B → Lower B                 (week = 4 sessions)

Meso (both splits):
  W1 RPE 7 → W2 RPE 7 → W3 RPE 8 → W4 RPE 8 → W5 RPE 9 → Deload week

Deload (one rotation, two halves):
  First half : 1/2 final-week sets · 1/2 reps · 100% weight
  Second half: 1/2 final-week sets · 1/2 reps ·  50% weight

Exercise keys are shared across splits for the same movement, so weights
carry over when you switch split or deload into a new one.

Model: complete your sets at the target RPE. That's it.
"""
from datetime import date

ACCUM_WEEKS = 5
RPE_PLAN    = [7, 7, 8, 8, 9]
DELOAD_RPE  = 5

PPL_SEQUENCE = ["push1", "pull1", "legs1", "push2", "pull2", "legs2"]

PPL_SESSIONS = {

    # ── PUSH 1 ────────────────────────────────────────────────────────────────
    "push1": {
        "name": "Push 1",
        "exercises": [
            {"key": "machine_chest_press", "slot": "Machine Chest Press",
             "default": "Machine Chest Press", "muscle": "chest",
             "sets": 3, "rep_range": "8-15",
             "note": "Flat/mid angle. Fixed path — safe to push RPE hard. Full stretch."},
            {"key": "db_incline_1", "slot": "DB Incline Press",
             "default": "Incline Dumbbell Press", "muscle": "chest",
             "sets": 3, "rep_range": "10-15",
             "note": "Kept as free weight — the deep stretch machines can't match."},
            {"key": "pec_dec", "slot": "Pec Dec Flye",
             "default": "Pec Dec Flye", "muscle": "chest",
             "sets": 3, "rep_range": "12-20",
             "note": "Stretch + peak contraction. Chase the squeeze, not the weight."},
            {"key": "machine_shoulder_press", "slot": "Machine Shoulder Press",
             "default": "Machine Shoulder Press", "muscle": "front/side delts",
             "sets": 3, "rep_range": "8-15",
             "note": "Vertical press, supported back. Front delts + tricep lockout."},
            {"key": "db_lateral_1", "slot": "DB Seated Lateral Raise",
             "default": "Seated Dumbbell Lateral Raise", "muscle": "side delts",
             "sets": 4, "rep_range": "15-25",
             "note": "Shoulder width. Light, elbows lead. 4 sets — delts are a priority."},
            {"key": "tricep_pushdown", "slot": "Tricep Pushdown",
             "default": "Cable Tricep Pushdown", "muscle": "triceps",
             "sets": 3, "rep_range": "10-20",
             "note": "Lateral/medial head. Elbows pinned, full lockout."},
        ],
    },

    # ── PULL 1 ────────────────────────────────────────────────────────────────
    "pull1": {
        "name": "Pull 1",
        "exercises": [
            {"key": "pulldown_normal_1", "slot": "Normal-Grip Pulldown",
             "default": "Normal-Grip Lat Pulldown", "muscle": "back",
             "sets": 3, "rep_range": "8-15",
             "note": "Back width. Full stretch at top, drive elbows down."},
            {"key": "cs_row_machine", "slot": "Machine Chest-Supported Row",
             "default": "Machine Chest-Supported Row", "muscle": "back",
             "sets": 3, "rep_range": "10-20",
             "note": "Back thickness + rear delt. Chest pad kills the cheat — push it."},
            {"key": "straight_arm_pd", "slot": "Straight-Arm Pulldown",
             "default": "Straight-Arm Pulldown", "muscle": "back",
             "sets": 3, "rep_range": "12-20",
             "note": "Lat isolation — arms straight, slight hinge, stretch and squeeze."},
            {"key": "rear_delt_machine", "slot": "Reverse Pec Dec",
             "default": "Reverse Pec Dec (Rear Delt)", "muscle": "rear delts",
             "sets": 3, "rep_range": "15-25",
             "note": "Rear delts — the 3D-shoulder piece. Machine = no momentum."},
            {"key": "standing_db_curl", "slot": "Standing DB Curl",
             "default": "Standing Dumbbell Curl", "muscle": "biceps",
             "sets": 3, "rep_range": "12-20",
             "note": "Full extension at the bottom, no swinging."},
            {"key": "cable_wrist_curl", "slot": "Cable Wrist Curl",
             "default": "Cable Wrist Curl", "muscle": "forearms",
             "sets": 3, "rep_range": "15-25",
             "note": "Flexors. Full ROM, let it roll to the fingertips."},
        ],
    },

    # ── LEGS 1 — quad emphasis ────────────────────────────────────────────────
    "legs1": {
        "name": "Legs 1",
        "exercises": [
            {"key": "decline_situp_1", "slot": "Decline Sit-ups",
             "default": "Decline Sit-up", "muscle": "abs",
             "sets": 3, "rep_range": "12-20",
             "note": "Controlled, don't yank the neck."},
            {"key": "leg_press_1", "slot": "Leg Press",
             "default": "Leg Press", "muscle": "quads",
             "sets": 3, "rep_range": "10-20",
             "note": "Deep ROM, no lockout rest. Quad-biased foot position."},
            {"key": "leg_ext", "slot": "Leg Extension",
             "default": "Leg Extension", "muscle": "quads",
             "sets": 3, "rep_range": "15-20",
             "note": "Pure quad. Squeeze at the top, control the negative."},
            {"key": "seated_leg_curl", "slot": "Seated Leg Curl",
             "default": "Seated Leg Curl", "muscle": "hamstrings",
             "sets": 3, "rep_range": "10-15",
             "note": "Seated = more hamstring stretch than lying."},
            {"key": "calf_1", "slot": "Standing Calf Raise",
             "default": "Standing Calf Raise", "muscle": "calves",
             "sets": 3, "rep_range": "10-15",
             "note": "Gastroc bias. Full stretch at the bottom, pause."},
        ],
    },

    # ── PUSH 2 ────────────────────────────────────────────────────────────────
    "push2": {
        "name": "Push 2",
        "exercises": [
            {"key": "incline_machine_press", "slot": "Incline Machine Press",
             "default": "Incline Machine Press", "muscle": "chest",
             "sets": 3, "rep_range": "8-15",
             "note": "Upper chest, fixed path. Push this one — no spotter needed."},
            {"key": "machine_chest_press_2", "slot": "Machine Chest Press",
             "default": "Machine Chest Press", "muscle": "chest",
             "sets": 3, "rep_range": "10-20",
             "note": "Second chest angle. Higher reps than Push 1."},
            {"key": "cable_flye", "slot": "Cable Flye",
             "default": "Cable Flye", "muscle": "chest",
             "sets": 3, "rep_range": "12-20",
             "note": "Constant tension through the whole arc. Deep stretch at the bottom."},
            {"key": "cable_lateral", "slot": "Cable Lateral Raise",
             "default": "Cable Lateral Raise", "muscle": "side delts",
             "sets": 4, "rep_range": "15-25",
             "note": "Constant tension on the side delt — different curve to Push 1's DBs."},
            {"key": "oh_tricep_ext", "slot": "Overhead Tricep Extension",
             "default": "Overhead Cable Tricep Extension", "muscle": "triceps",
             "sets": 3, "rep_range": "10-20",
             "note": "Long-head stretch overhead — best tricep hypertrophy stimulus."},
            {"key": "tricep_machine", "slot": "Machine Tricep Extension",
             "default": "Machine Tricep Extension", "muscle": "triceps",
             "sets": 3, "rep_range": "12-20",
             "note": "Second tricep angle, zero stabiliser demand. Take it close to failure."},
        ],
    },

    # ── PULL 2 ────────────────────────────────────────────────────────────────
    "pull2": {
        "name": "Pull 2",
        "exercises": [
            {"key": "pulldown_underhand", "slot": "Underhand Pulldown",
             "default": "Underhand Lat Pulldown", "muscle": "back",
             "sets": 3, "rep_range": "8-15",
             "note": "Lats + heavy bicep involvement. Different grip to Pull 1."},
            {"key": "seated_cable_row", "slot": "Seated Cable Row",
             "default": "Seated Cable Row", "muscle": "back",
             "sets": 3, "rep_range": "10-20",
             "note": "Thickness. Squeeze the mid-back, don't rock for momentum."},
            {"key": "machine_row_high", "slot": "Machine High Row",
             "default": "Machine High Row", "muscle": "back",
             "sets": 3, "rep_range": "12-20",
             "note": "Upper back + rear delt sweep. Supported, so push the RPE."},
            {"key": "cable_upright_row", "slot": "Cable Upright Row",
             "default": "Cable Upright Row", "muscle": "traps/delts",
             "sets": 3, "rep_range": "15-20",
             "note": "Traps + side delts. Elbows lead, pull to upper chest."},
            {"key": "ez_bar_curl", "slot": "EZ Bar Curl",
             "default": "EZ-Bar Curl", "muscle": "biceps",
             "sets": 3, "rep_range": "12-20",
             "note": "Easier on the wrists than straight bar. Full extension."},
            {"key": "db_wrist_curl", "slot": "DB Wrist Curl",
             "default": "Dumbbell Wrist Curl", "muscle": "forearms",
             "sets": 3, "rep_range": "15-25",
             "note": "Forearms 2nd hit of the week. Full ROM."},
        ],
    },

    # ── LEGS 2 — hinge emphasis ───────────────────────────────────────────────
    "legs2": {
        "name": "Legs 2",
        "exercises": [
            {"key": "decline_situp_2", "slot": "Decline Sit-ups",
             "default": "Decline Sit-up", "muscle": "abs",
             "sets": 3, "rep_range": "12-20",
             "note": "Controlled tempo."},
            {"key": "seated_leg_curl_2", "slot": "Seated Leg Curl",
             "default": "Seated Leg Curl", "muscle": "hamstrings",
             "sets": 3, "rep_range": "12-20",
             "note": "Hamstring emphasis day — lead with it while you're fresh."},
            {"key": "machine_hamstring_2", "slot": "Lying Leg Curl",
             "default": "Lying Leg Curl", "muscle": "hamstrings",
             "sets": 3, "rep_range": "10-15",
             "note": "Second hamstring angle — lying hits a different hip position."},
            {"key": "hack_squat", "slot": "Hack Squat",
             "default": "Hack Squat", "muscle": "quads",
             "sets": 3, "rep_range": "10-15",
             "note": "Machine squat pattern — deep knee flexion, zero spinal load."},
            {"key": "calf_2", "slot": "Seated Calf Raise",
             "default": "Seated Calf Raise", "muscle": "calves",
             "sets": 3, "rep_range": "12-20",
             "note": "Soleus bias vs Legs 1's standing. Full stretch."},
        ],
    },
}


# ── 4-DAY UPPER / LOWER ───────────────────────────────────────────────────────
# Upper 1: chest first · Upper 2: back first — each gets a fresh heavy day.
# ▲ heavy anchor leads every day (keeping load high preserves muscle on a cut).
# Arms and calves/forearms are supersets ({"superset": [a, b]}): a set of A,
# straight into B, then rest — non-competing muscles, so it only saves time.
# Mostly barbell / dumbbell; machines only where there's no free-weight version.

UL_SEQUENCE = ["upper_a", "lower_a", "upper_b", "lower_b"]

UL_SESSIONS = {'upper_a': {'name': 'Upper 1  —  Chest first',
             'exercises': [{'key': 'bb_bench',
                            'slot': 'Barbell Bench Press',
                            'default': 'Barbell Bench Press',
                            'muscle': 'chest',
                            'sets': 4,
                            'rep_range': '5-8',
                            'note': 'Chest anchor. ~2s down, touch chest, drive. Heavy is the '
                                    'point on a cut.',
                            'heavy': True},
                           {'key': 'db_flye',
                            'slot': 'DB Flye',
                            'default': 'Flat Dumbbell Flye',
                            'muscle': 'chest',
                            'sets': 3,
                            'rep_range': '10-15',
                            'note': 'Deep stretch at the bottom, soft elbows. Stop where your '
                                    'shoulders say stop.'},
                           {'key': 'pulldown_normal_1',
                            'slot': 'Pull-up / Lat Pulldown',
                            'default': 'Pull-up (or Lat Pulldown)',
                            'muscle': 'back',
                            'sets': 3,
                            'rep_range': '6-10',
                            'note': 'Vertical pull — back width. Full hang/stretch at the top, '
                                    'elbows to ribs.'},
                           {'key': 'db_row',
                            'slot': 'One-Arm DB Row',
                            'default': 'One-Arm Dumbbell Row',
                            'muscle': 'back',
                            'sets': 3,
                            'rep_range': '8-12',
                            'note': 'Horizontal pull — thickness. Long stretch at the bottom, pull '
                                    'to the hip.'},
                           {'key': 'db_lateral_1',
                            'slot': 'DB Lateral Raise',
                            'default': 'Dumbbell Lateral Raise',
                            'muscle': 'side delts',
                            'sets': 4,
                            'rep_range': '12-20',
                            'note': 'Priority. Light, elbows lead, slight forward lean. Short rest '
                                    '(60s).'},
                           {'superset': [{'key': 'ez_skullcrusher',
                                          'slot': 'EZ Skull Crusher',
                                          'default': 'EZ-Bar Skull Crusher',
                                          'muscle': 'triceps',
                                          'sets': 3,
                                          'rep_range': '8-12',
                                          'note': 'Lower behind the head for long-head stretch.'},
                                         {'key': 'bb_curl',
                                          'slot': 'Barbell Curl',
                                          'default': 'Barbell Curl',
                                          'muscle': 'biceps',
                                          'sets': 3,
                                          'rep_range': '8-12',
                                          'note': 'Strict — no hip swing. Full extension at the '
                                                  'bottom.'}]}]},
 'lower_a': {'name': 'Lower 1  —  Quad focus',
             'exercises': [{'key': 'bb_squat',
                            'slot': 'Barbell Squat',
                            'default': 'High-Bar Back Squat',
                            'muscle': 'quads',
                            'sets': 3,
                            'rep_range': '5-8',
                            'note': 'Quad anchor. Upright, full depth, controlled descent.',
                            'heavy': True},
                           {'key': 'leg_ext',
                            'slot': 'Leg Extension',
                            'default': 'Leg Extension',
                            'muscle': 'quads',
                            'sets': 3,
                            'rep_range': '12-15',
                            'note': 'Squeeze at the top, slow negative.'},
                           {'key': 'seated_leg_curl',
                            'slot': 'Seated Leg Curl',
                            'default': 'Seated Leg Curl',
                            'muscle': 'hamstrings',
                            'sets': 3,
                            'rep_range': '10-15',
                            'note': 'Seated = more hamstring stretch than lying.'},
                           {'superset': [{'key': 'calf_1',
                                          'slot': 'Standing Calf Raise',
                                          'default': 'Standing Calf Raise',
                                          'muscle': 'calves',
                                          'sets': 3,
                                          'rep_range': '10-15',
                                          'note': 'Full stretch at the bottom, 1s pause.'},
                                         {'key': 'bb_wrist_curl',
                                          'slot': 'Barbell Wrist Curl',
                                          'default': 'Barbell Wrist Curl',
                                          'muscle': 'forearms',
                                          'sets': 3,
                                          'rep_range': '12-20',
                                          'note': 'Flexors. Let the bar roll to your fingertips, '
                                                  'then curl up.'}]}]},
 'upper_b': {'name': 'Upper 2  —  Back first',
             'exercises': [{'key': 'bb_row',
                            'slot': 'Barbell Row',
                            'default': 'Barbell Row',
                            'muscle': 'back',
                            'sets': 4,
                            'rep_range': '5-8',
                            'note': 'Back anchor. Strict, ~45° torso, pull to lower ribs. Heavy, '
                                    'no heaving.',
                            'heavy': True},
                           {'key': 'pulldown_underhand',
                            'slot': 'Chin-up / Underhand Pulldown',
                            'default': 'Chin-up (or Underhand Pulldown)',
                            'muscle': 'back',
                            'sets': 3,
                            'rep_range': '6-10',
                            'note': 'Vertical pull, underhand — lats plus extra biceps.'},
                           {'key': 'db_incline_1',
                            'slot': 'Incline DB Press',
                            'default': 'Incline Dumbbell Press',
                            'muscle': 'chest',
                            'sets': 3,
                            'rep_range': '6-10',
                            'note': 'Upper chest. 30°, deep stretch at the bottom.'},
                           {'key': 'incline_db_flye',
                            'slot': 'Incline DB Flye',
                            'default': 'Incline Dumbbell Flye',
                            'muscle': 'chest',
                            'sets': 3,
                            'rep_range': '10-15',
                            'note': 'Upper-chest stretch. Same bench angle as the press.'},
                           {'key': 'cable_lateral',
                            'slot': 'Lateral Raise (cable or DB)',
                            'default': 'Cable Lateral Raise',
                            'muscle': 'side delts',
                            'sets': 4,
                            'rep_range': '12-20',
                            'note': 'Priority. Cable gives tension at the bottom; seated DB if no '
                                    'cable free.'},
                           {'superset': [{'key': 'incline_db_curl',
                                          'slot': 'Incline DB Curl',
                                          'default': 'Incline Dumbbell Curl',
                                          'muscle': 'biceps',
                                          'sets': 3,
                                          'rep_range': '8-12',
                                          'note': 'Long-head stretch — arms hang behind you. No '
                                                  'swinging.'},
                                         {'key': 'oh_tricep_ext',
                                          'slot': 'Overhead DB Extension',
                                          'default': 'Overhead Dumbbell Extension',
                                          'muscle': 'triceps',
                                          'sets': 3,
                                          'rep_range': '8-12',
                                          'note': 'Long-head stretch overhead. Elbows in, full '
                                                  'lockout.'}]}]},
 'lower_b': {'name': 'Lower 2  —  Hamstring focus',
             'exercises': [{'key': 'bb_rdl',
                            'slot': 'Romanian Deadlift',
                            'default': 'Barbell Romanian Deadlift',
                            'muscle': 'hamstrings',
                            'sets': 3,
                            'rep_range': '6-10',
                            'note': 'Posterior-chain anchor. Hips back, soft knees, stretch hard, '
                                    "don't round.",
                            'heavy': True},
                           {'key': 'machine_hamstring_2',
                            'slot': 'Lying Leg Curl',
                            'default': 'Lying Leg Curl',
                            'muscle': 'hamstrings',
                            'sets': 3,
                            'rep_range': '10-15',
                            'note': "Different hip angle to Lower 1's seated curl."},
                           {'key': 'leg_ext_2',
                            'slot': 'Leg Extension',
                            'default': 'Leg Extension',
                            'muscle': 'quads',
                            'sets': 3,
                            'rep_range': '12-15',
                            'note': 'Keeps quads at 2x/week without a second heavy squat.'},
                           {'superset': [{'key': 'calf_2',
                                          'slot': 'Seated Calf Raise',
                                          'default': 'Seated Calf Raise',
                                          'muscle': 'calves',
                                          'sets': 3,
                                          'rep_range': '12-20',
                                          'note': "Soleus bias vs Lower 1's standing. Full "
                                                  'stretch.'},
                                         {'key': 'reverse_curl',
                                          'slot': 'Barbell Reverse Curl',
                                          'default': 'EZ/Barbell Reverse Curl',
                                          'muscle': 'forearms',
                                          'sets': 3,
                                          'rep_range': '10-15',
                                          'note': 'Extensors + brachialis — the top-of-forearm '
                                                  'thickness.'}]}]}}


# ── 5-DAY FULL BODY ───────────────────────────────────────────────────────────
# Heavy anchor on Days 1, 3, 5 (bench / squat / row); Days 2 and 4 lighter.
# Day 2 hamstrings: Smith-machine Nordic curl (negatives) + lying leg curl.
# Squat day sits BEFORE the walking-lunge day so lunge soreness can't hurt it.
# Same movement = same key across days, so weights carry between them.

FB_SEQUENCE = ["fb1", "fb2", "fb3", "fb4", "fb5"]

FB_SESSIONS = {'fb1': {'name': 'Full Body 1  —  Chest + quads',
         'exercises': [{'key': 'bb_bench',
                        'slot': 'Barbell Bench Press',
                        'default': 'Barbell Bench Press',
                        'muscle': 'chest',
                        'sets': 4,
                        'rep_range': '5-8',
                        'note': 'Chest anchor. ~2s down, touch chest, drive. Heavy on a cut.',
                        'heavy': True},
                       {'key': 'db_incline_1',
                        'slot': 'Incline Press (lighter)',
                        'default': 'Incline Dumbbell Press',
                        'muscle': 'chest',
                        'sets': 3,
                        'rep_range': '8-12',
                        'note': 'DB, barbell or machine. Upper chest, deep stretch, not to '
                                'failure.'},
                       {'key': 'leg_ext',
                        'slot': 'Leg Extension',
                        'default': 'Leg Extension',
                        'muscle': 'quads',
                        'sets': 3,
                        'rep_range': '12-15',
                        'note': 'Squeeze at the top, slow negative.'},
                       {'key': 'db_lateral_1',
                        'slot': 'Lateral Raise',
                        'default': 'Dumbbell Lateral Raise',
                        'muscle': 'side delts',
                        'sets': 3,
                        'rep_range': '12-20',
                        'note': 'Priority. Light, elbows lead, slight forward lean.'},
                       {'superset': [{'key': 'tricep_pushdown',
                                      'slot': 'Cable Pushdown',
                                      'default': 'Cable Tricep Pushdown',
                                      'muscle': 'triceps',
                                      'sets': 3,
                                      'rep_range': '10-15',
                                      'note': 'Elbows pinned, full lockout.'},
                                     {'key': 'cable_oh_ext',
                                      'slot': 'Cable Overhead Extension',
                                      'default': 'Cable Overhead Tricep Extension',
                                      'muscle': 'triceps',
                                      'sets': 3,
                                      'rep_range': '10-15',
                                      'note': 'Long-head stretch overhead.'}]}]},
 'fb2': {'name': 'Full Body 2  —  Hams + back',
         'exercises': [{'key': 'nordic_curl',
                        'slot': 'Nordic Curl (Smith)',
                        'default': 'Nordic Curl — Smith Machine',
                        'muscle': 'hamstrings',
                        'sets': 2,
                        'rep_range': '3-6',
                        'note': 'Smith bar low, heels hooked under it, pad under knees. Straight '
                                'line knees-to-head, lower as SLOWLY as you can, catch on your '
                                'hands, push back up. Negatives only to start. Weight: 0, or '
                                'band assistance in kg if you use one. Add a 3rd set after 2-3 '
                                'weeks once the soreness settles.'},
                       {'key': 'machine_hamstring_2',
                        'slot': 'Lying Leg Curl',
                        'default': 'Lying Leg Curl',
                        'muscle': 'hamstrings',
                        'sets': 3,
                        'rep_range': '10-15',
                        'note': 'Knee-flexion hams to go with the hinge.'},
                       {'key': 'pulldown_normal_1',
                        'slot': 'Lat Pulldown',
                        'default': 'Lat Pulldown',
                        'muscle': 'back',
                        'sets': 3,
                        'rep_range': '8-12',
                        'note': 'Full stretch at the top, elbows to ribs.'},
                       {'superset': [{'key': 'db_lateral_1',
                                      'slot': 'Lateral Raise',
                                      'default': 'Dumbbell Lateral Raise',
                                      'muscle': 'side delts',
                                      'sets': 3,
                                      'rep_range': '12-20',
                                      'note': 'Priority. Superset with calves to save time.'},
                                     {'key': 'calf_1',
                                      'slot': 'Calf Raise',
                                      'default': 'Standing Calf Raise',
                                      'muscle': 'calves',
                                      'sets': 3,
                                      'rep_range': '10-15',
                                      'note': 'Full stretch at the bottom, 1s pause.'}]},
                       {'superset': [{'key': 'ez_bar_curl',
                                      'slot': 'EZ Bar Curl',
                                      'default': 'EZ-Bar Curl',
                                      'muscle': 'biceps',
                                      'sets': 3,
                                      'rep_range': '8-12',
                                      'note': 'Strict, full extension at the bottom.'},
                                     {'key': 'incline_db_curl',
                                      'slot': 'Incline DB Curl',
                                      'default': 'Incline Dumbbell Curl',
                                      'muscle': 'biceps',
                                      'sets': 3,
                                      'rep_range': '10-15',
                                      'note': 'Long-head stretch — arms hang behind you.'}]}]},
 'fb3': {'name': 'Full Body 3  —  Quads + chest',
         'exercises': [{'key': 'bb_squat',
                        'slot': 'Back Squat',
                        'default': 'High-Bar Back Squat',
                        'muscle': 'quads',
                        'sets': 3,
                        'rep_range': '5-8',
                        'note': 'Quad anchor. Upright, full depth, controlled.',
                        'heavy': True},
                       {'key': 'leg_ext',
                        'slot': 'Leg Extension',
                        'default': 'Leg Extension',
                        'muscle': 'quads',
                        'sets': 2,
                        'rep_range': '12-15',
                        'note': 'Two crisp sets after the squat.'},
                       {'key': 'machine_chest_press',
                        'slot': 'Machine Chest Press',
                        'default': 'Machine Chest Press',
                        'muscle': 'chest',
                        'sets': 3,
                        'rep_range': '8-12',
                        'note': 'Second chest day — fixed path, push it close.'},
                       {'superset': [{'key': 'tricep_pushdown',
                                      'slot': 'Cable Pushdown',
                                      'default': 'Cable Tricep Pushdown',
                                      'muscle': 'triceps',
                                      'sets': 3,
                                      'rep_range': '10-15',
                                      'note': 'Elbows pinned, full lockout.'},
                                     {'key': 'db_lateral_1',
                                      'slot': 'Lateral Raise',
                                      'default': 'Dumbbell Lateral Raise',
                                      'muscle': 'side delts',
                                      'sets': 3,
                                      'rep_range': '12-20',
                                      'note': 'Swapped in for the upright row — keeps upright rows '
                                              'to once a week.'}]}]},
 'fb4': {'name': 'Full Body 4  —  Glutes + delts (lighter day)',
         'exercises': [{'key': 'db_lunge',
                        'slot': 'DB Walking Lunge',
                        'default': 'Dumbbell Walking Lunge',
                        'muscle': 'glutes/quads',
                        'sets': 3,
                        'rep_range': '10-12/leg',
                        'note': "Long strides for glutes. Expect soreness the first week — that's "
                                'why squats come first.'},
                       {'key': 'ez_upright_row',
                        'slot': 'EZ Upright Row',
                        'default': 'EZ-Bar Upright Row',
                        'muscle': 'traps/delts',
                        'sets': 3,
                        'rep_range': '10-15',
                        'note': 'Wide grip, pull to lower chest, elbows lead. Once a week to spare '
                                'the shoulders.'},
                       {'superset': [{'key': 'db_lateral_1',
                                      'slot': 'Lateral Raise',
                                      'default': 'Dumbbell Lateral Raise',
                                      'muscle': 'side delts',
                                      'sets': 3,
                                      'rep_range': '12-20',
                                      'note': 'Priority. Light, elbows lead, slight forward lean.'},
                                     {'key': 'face_pull',
                                      'slot': 'Face Pull',
                                      'default': 'Cable Face Pull',
                                      'muscle': 'rear delts',
                                      'sets': 3,
                                      'rep_range': '15-20',
                                      'note': 'Rear delts + shoulder health. Pull to forehead, '
                                              'elbows high.'}]},
                       {'superset': [{'key': 'stair_calf',
                                      'slot': 'Stair Calf Raise',
                                      'default': 'Stair / Step Calf Raise',
                                      'muscle': 'calves',
                                      'sets': 3,
                                      'rep_range': '12-20',
                                      'note': 'Heel all the way down off the step — the stretch is '
                                              'the stimulus.'},
                                     {'key': 'db_wrist_curl',
                                      'slot': 'DB Wrist Curl',
                                      'default': 'Dumbbell Wrist Curl',
                                      'muscle': 'forearms',
                                      'sets': 3,
                                      'rep_range': '15-20',
                                      'note': 'Standing or seated. Full ROM, roll to the '
                                              'fingertips.'}]}]},
 'fb5': {'name': 'Full Body 5  —  Back + hams',
         'exercises': [{'key': 'bb_row',
                        'slot': 'Barbell Row',
                        'default': 'Barbell Row',
                        'muscle': 'back',
                        'sets': 4,
                        'rep_range': '5-8',
                        'note': 'Back anchor. Strict, ~45° torso, pull to lower ribs.',
                        'heavy': True},
                       {'key': 'pulldown_normal_1',
                        'slot': 'Lat Pulldown',
                        'default': 'Lat Pulldown',
                        'muscle': 'back',
                        'sets': 3,
                        'rep_range': '8-12',
                        'note': 'Full stretch at the top.'},
                       {'key': 'seated_leg_curl',
                        'slot': 'Seated Leg Curl',
                        'default': 'Seated Leg Curl',
                        'muscle': 'hamstrings',
                        'sets': 3,
                        'rep_range': '10-15',
                        'note': "Seated = more stretch than Day 2's lying curl."},
                       {'superset': [{'key': 'ez_bar_curl',
                                      'slot': 'EZ Bar Curl',
                                      'default': 'EZ-Bar Curl',
                                      'muscle': 'biceps',
                                      'sets': 3,
                                      'rep_range': '8-12',
                                      'note': 'Strict, full extension.'},
                                     {'key': 'reverse_curl',
                                      'slot': 'Reverse Curl',
                                      'default': 'EZ-Bar Reverse Curl',
                                      'muscle': 'forearms',
                                      'sets': 3,
                                      'rep_range': '10-15',
                                      'note': 'Forearm extensors + brachialis — 2nd forearm '
                                              'day.'}]},
                       {'key': 'db_lateral_1',
                        'slot': 'Lateral Raise',
                        'default': 'Dumbbell Lateral Raise',
                        'muscle': 'side delts',
                        'sets': 3,
                        'rep_range': '12-20',
                        'note': 'Priority. Light, elbows lead, slight forward lean.'}]}}


def members(item):
    """A session item is a single exercise or {"superset": [a, b]}."""
    return item["superset"] if "superset" in item else [item]


def item_slot(item):
    return "  ⇄  ".join(m["slot"] for m in members(item))


def flat(exercises):
    return [m for it in exercises for m in members(it)]


SPLITS = {
    "ul4":  {"name": "4-Day Upper/Lower", "sequence": UL_SEQUENCE,  "sessions": UL_SESSIONS},
    "fb5":  {"name": "5-Day Full Body",   "sequence": FB_SEQUENCE,  "sessions": FB_SESSIONS},
    "ppl6": {"name": "6-Day PPL",         "sequence": PPL_SEQUENCE, "sessions": PPL_SESSIONS},
}
DEFAULT_SPLIT = "ul4"

# Merged lookup by day key (day keys are unique across splits) — for history/resume.
SESSIONS = {**PPL_SESSIONS, **UL_SESSIONS, **FB_SESSIONS}
DAY_SEQUENCE = PPL_SEQUENCE   # legacy default


def split_of(meso):
    return (meso or {}).get("split", "ppl6")


def seq(meso):
    return SPLITS[split_of(meso)]["sequence"]


def split_name(meso_or_key):
    key = meso_or_key if isinstance(meso_or_key, str) else split_of(meso_or_key)
    return SPLITS[key]["name"]


# ── Meso lifecycle ────────────────────────────────────────────────────────────

def _build_state(split):
    state = {}
    for day in SPLITS[split]["sessions"].values():
        for ex in flat(day["exercises"]):
            if ex["key"] not in state:
                state[ex["key"]] = {
                    "name": ex["default"],
                    "last_weight": None,
                    "last_reps": None,
                    "w3_weight": None,   # snapshot of FINAL accumulation week
                    "w3_reps": None,
                }
    return state


def _carry_over(state, prev_state, as_deload_base=False):
    """Copy names/weights for any exercise key the old program also had."""
    if not prev_state:
        return 0
    n = 0
    for key, st in state.items():
        old = prev_state.get(key)
        if not old:
            continue
        w = old.get("w3_weight") or old.get("last_weight")
        r = old.get("w3_reps") or old.get("last_reps")
        st["name"] = old.get("name", st["name"])
        # Prefer most recent working numbers for a fresh meso
        st["last_weight"] = old.get("last_weight") or w
        st["last_reps"] = old.get("last_reps") or r
        if as_deload_base:
            st["w3_weight"], st["w3_reps"] = w, r
        if st["last_weight"] is not None:
            n += 1
    return n


def new_meso(split=DEFAULT_SPLIT, prev_state=None):
    meso = {
        "type": "rpe_meso_v5",
        "split": split,
        "start_date": str(date.today()),
        "total_weeks": ACCUM_WEEKS,
        "rpe_plan": RPE_PLAN[:],
        "current_week": 1,
        "session_number": 0,
        "day_index": 0,
        "is_deload": False,
        "deload_session": 0,
        "deload_done": False,
        "state": _build_state(split),
    }
    meso["carried"] = _carry_over(meso["state"], prev_state)
    return meso


def get_current_rpe(meso):
    if meso.get("is_deload"):
        return DELOAD_RPE
    wk_n = meso["current_week"]
    plan = meso["rpe_plan"]
    return plan[wk_n - 1] if 1 <= wk_n <= len(plan) else plan[-1]


def deload_phase(meso):
    """1 = first half (100% weight), 2 = second half (50% weight). 0 = not deloading."""
    if not meso.get("is_deload"):
        return 0
    half = len(seq(meso)) // 2
    return 1 if meso.get("deload_session", 0) < half else 2


def get_next_session(meso):
    sq = seq(meso)
    key = sq[meso["day_index"] % len(sq)]
    return key, SESSIONS[key]


def advance_session(meso):
    sq = seq(meso)
    was_deload = meso.get("is_deload", False)
    meso["session_number"] += 1
    meso["day_index"] = (meso["day_index"] + 1) % len(sq)

    if was_deload:
        meso["deload_session"] = meso.get("deload_session", 0) + 1
        if meso["deload_session"] >= len(sq):
            meso["deload_done"] = True
    elif meso["session_number"] % len(sq) == 0:
        meso["current_week"] += 1
        if meso["current_week"] > meso["total_weeks"]:
            meso["is_deload"] = True
            meso["deload_session"] = 0
    return meso


# ── Deload prescription ───────────────────────────────────────────────────────

def planned_sets(ex, meso):
    if meso.get("is_deload"):
        return max(1, (ex["sets"] + 1) // 2)
    return ex["sets"]


def deload_targets(st, phase):
    w3w = st.get("w3_weight")
    w3r = st.get("w3_reps")
    if w3w is None:
        w3w = st.get("last_weight")
    if w3r is None:
        w3r = st.get("last_reps")
    tw = tr = None
    if w3w is not None:
        tw = round(w3w if phase == 1 else w3w * 0.5, 2)
    if w3r is not None:
        tr = max(1, int(round(w3r * 0.5)))
    return tw, tr


def snapshot_w3(meso, key, weight, reps):
    """Store FINAL accumulation week performance to base the deload on."""
    if meso.get("current_week") == meso.get("total_weeks") and not meso.get("is_deload"):
        st = meso["state"].get(key)
        if st is not None:
            st["w3_weight"] = weight
            st["w3_reps"] = reps


# ── Last-time lookup ──────────────────────────────────────────────────────────

def last_first_set(sessions, day_key, ex_slot, before_session_n=None):
    """Most recent logged FIRST SET for this exercise on this day → (weight, reps, week)."""
    for s in reversed(sessions):
        if s.get("day") != day_key:
            continue
        if before_session_n is not None and s.get("session_n", 0) >= before_session_n:
            continue
        for ex in s.get("exercises", []):
            if ex.get("slot") == ex_slot and ex.get("sets"):
                first = ex["sets"][0]
                return first.get("weight"), first.get("reps"), s.get("week")
    return None


# ── Standalone deload (re-entry after a layoff) ───────────────────────────────

def new_deload_only(split=DEFAULT_SPLIT, prev_state=None):
    """
    One deload rotation of the chosen split, no accumulation before it.
    Carries last-known weights so the deload has targets; after a layoff those
    may be stale — RPE 5 is the real rule.
    """
    meso = new_meso(split)
    meso["is_deload"] = True
    meso["deload_only"] = True
    meso["deload_session"] = 0
    meso["current_week"] = 0
    meso["carried"] = _carry_over(meso["state"], prev_state, as_deload_base=True)
    return meso


# ── Recovery: rebuild a lost program from the session log ─────────────────────

def _day_split(day_key):
    for k, sp in SPLITS.items():
        if day_key in sp["sequence"]:
            return k
    return None


def rebuild_from_sessions(sessions):
    """
    Reconstruct the current program from logged sessions.
    The current meso = the trailing run of sessions on one split, counting
    back to its session 1. Weights come from the whole history.
    Returns a meso dict, or None if there's nothing to rebuild from.
    """
    if not sessions:
        return None
    split = _day_split(sessions[-1].get("day"))
    if not split:
        return None

    block = []
    for s in reversed(sessions):
        if _day_split(s.get("day")) != split:
            break
        block.append(s)
        if s.get("session_n") == 1:
            break
    block.reverse()

    first = block[0]
    if first.get("is_deload") and first.get("week") == 0:
        meso = new_deload_only(split)
    else:
        meso = new_meso(split)
    meso["start_date"] = first.get("date", meso["start_date"])

    done = max(block[-1].get("session_n", len(block)), len(block))
    for _ in range(done):
        advance_session(meso)

    # Weights/names from the full history, latest wins.
    by_slot = {}
    for dk in SPLITS[split]["sequence"]:
        for ex in flat(SESSIONS[dk]["exercises"]):
            by_slot[(dk, ex["slot"])] = ex["key"]
    for s in sessions:
        for e in s.get("exercises", []):
            key = by_slot.get((s.get("day"), e.get("slot")))
            if not key or not e.get("sets") or key not in meso["state"]:
                continue
            st = meso["state"][key]
            st["name"] = e.get("name", st["name"])
            st["last_weight"] = e["sets"][-1]["weight"]
            st["last_reps"] = e["sets"][-1]["reps"]
            if s.get("week") == ACCUM_WEEKS and not s.get("is_deload"):
                st["w3_weight"] = e["sets"][0]["weight"]
                st["w3_reps"] = e["sets"][0]["reps"]

    meso["rebuilt_from"] = len(block)
    return meso
