"""Generate the 22-week trail 10K plan as one YAML file per block in plans/10k/.

Goals: a practice trail 5K on Sat 6 Feb 2027 (week 10), then FINISH a trail 10K on
Tue 27 Apr 2027 (week 22); no time goal. Method: run/walk throughout, races included,
with 3 load weeks + 1 recovery week. All running is easy; the only faster work is strides.
Progression from week 9: long session at most ~10% longer than the longest of the
previous 30 days, weekly running minutes at most ~15% above the previous load week.
Trail rules in every session: hike the climbs, walk technical descents, HR <= 148
(top of Z2) on the flats. If a long session felt hard, repeat that week.
"""
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent
START_MONDAY = date(2026, 11, 23)  # week 1

# Weeks from REPEAT_FROM on start one week later: W5 (21-27 Dec 2026) had 1 of 3 runs and no
# bike, so 28 Dec - 3 Jan repeats an easier W5 (plans/adhoc.yaml) and W6 starts Mon 4 Jan 2027.
REPEAT_FROM = 6


def week_monday(n):
    return START_MONDAY + timedelta(weeks=n - 1 + (1 if n >= REPEAT_FROM else 0))
EASY = "Z1-Z2 HR"                   # <= 148 bpm since 25 Nov 2026 (max 183, LTHR 167); was 140


def d(sec):
    return f"{sec // 60}m" if sec % 60 == 0 else f"{sec}s"


WU_WALK = "Warmup\n- Brisk walk 5m\n"
CD_WALK = "Cooldown\n- Easy walk 5m\n"
WU_JOG = f"Warmup\n- Easy jog/walk 10m {EASY}\n"
CD_JOG = f"Cooldown\n- Easy jog/walk 10m {EASY}\n"
STRIDES = "Strides 4x\n- Relaxed pickup 15s\n- Walk 45s\n"
DRILLS = "Drills 2x\n- High knees 20s\n- Walk 40s\n- Butt kicks 20s\n- Walk 40s\n"


def runwalk(note, reps, run_s, walk_s, strides=False, drills=False):
    parts = [note + "\n", WU_WALK]
    if drills:
        parts.append(DRILLS)
    parts.append(f"Run/walk {reps}x\n- Run slow {d(run_s)} {EASY}\n- Walk {d(walk_s)}\n")
    if strides:
        parts.append(STRIDES)
    parts.append(CD_WALK)
    return "\n".join(parts), reps * run_s / 60


def race(note, reps, run_s, walk_s, run_minutes):
    """Run/walk race session with spare repeats; run_minutes is the expected running time."""
    body = (f"{note}\n\n{WU_WALK}\nRun/walk {reps}x\n- Run slow {d(run_s)} {EASY}\n- Walk {d(walk_s)}\n")
    return body, run_minutes


N_LONG = "Long trail session: time on feet matters, not pace. Hike every climb, walk technical descents, walk 1 min whenever HR goes above 148. Run segments at 7:15-8:00/km even when HR feels low: at your weight, impact on tendons and joints, not HR, sets the limit."
N_RW = "Run/walk: walk breaks are part of the plan, not a failure. Short, light steps; hike the climbs, walk technical descents. Run segments at 7:15-8:00/km even when HR feels low: at your weight, impact on tendons and joints, not HR, sets the limit."
N_REC = "Recovery week: less volume so the last three weeks sink in. Keep the running slow, 7:15-8:00/km, even when HR feels low."

# (week, block, [(day_offset, name, (description, run_minutes)), ...])
W = []
def wk(n, block, tue, thu, sat):
    days = [(1, "Tue", tue), (3, "Thu", thu), (5, "Sat", sat)]
    W.append((n, block, [x for x in days if x[2] is not None]))

# Block 1: Base 1 (general preparation / anatomical adaptation)
wk(1, 1, runwalk(N_RW, 8, 60, 120), runwalk(N_RW, 7, 60, 120), runwalk(N_LONG, 10, 60, 120))
wk(2, 1, runwalk(N_RW, 7, 90, 120), runwalk(N_RW, 6, 90, 120), runwalk(N_LONG, 9, 90, 120))
wk(3, 1, runwalk(N_RW, 7, 120, 120), runwalk(N_RW, 6, 120, 120), runwalk(N_LONG, 9, 120, 120))
wk(4, 1, runwalk(N_REC, 6, 90, 120), runwalk(N_REC, 5, 90, 120), runwalk(N_REC, 7, 90, 120))
# Block 2: Base 2 (longer run segments, first strides)
wk(5, 2, runwalk(N_RW, 5, 180, 120, strides=True), runwalk(N_RW, 5, 180, 120), runwalk(N_LONG, 7, 180, 120))
# W6-W8 reduced 30 Dec 2026: +7-8% per load week from the 45 run-min W5 repeat, and no run more than
# 10% longer than the longest of the previous 30 days.
wk(6, 2, runwalk(N_RW, 4, 240, 90), runwalk(N_RW, 3, 240, 90), runwalk(N_LONG, 5, 240, 90))
wk(7, 2, runwalk(N_RW, 4, 240, 90, strides=True), runwalk(N_RW, 3, 240, 90), runwalk(N_LONG, 6, 240, 90))
wk(8, 2, runwalk(N_REC, 3, 240, 90), runwalk(N_REC, 3, 240, 90), runwalk(N_REC, 4, 240, 90))
# Block 3: Base 3 (5-min segments, practice 5K). Weeks 9-22 rebuilt 1 Jan 2027 around the two races.
N_5K = ("Trail 5K practice race: an easy rehearsal, not a test. Start at the back, run 4 min / walk 90 s from the "
        "first minute, hike every climb, walk technical descents. Spare repeats are included: stop at the finish.")
N_10K = ("Trail 10K finish. Start slower than feels necessary, run 5 min / walk 1 min from the first minute, hike every "
         "climb, walk technical descents, walk whenever HR goes above 148 on the flats. Finishing is the goal; "
         "pace doesn't matter. Spare repeats are included: stop at the finish.")
N_TAPER = "Taper: less running so the legs are fresh. Keep it slow, 7:15-8:00/km, even when HR feels low."
wk(9, 3, runwalk(N_RW, 4, 240, 90, strides=True), runwalk(N_RW, 3, 240, 90), runwalk(N_LONG, 5, 300, 90))
wk(10, 3, runwalk(N_TAPER, 3, 240, 90, strides=True), runwalk(N_TAPER, 2, 240, 90), race(N_5K, 9, 240, 90, 32))
wk(11, 3, runwalk(N_RW, 3, 240, 90), runwalk(N_RW, 3, 240, 90), runwalk(N_LONG, 6, 300, 90))
wk(12, 3, runwalk(N_REC, 3, 240, 90), runwalk(N_REC, 2, 300, 90), runwalk(N_REC, 4, 300, 90))
# Block 4: Build 1 (longer segments, 1-min walks, long sessions on hilly trail)
wk(13, 4, runwalk(N_RW, 3, 300, 60, strides=True, drills=True), runwalk(N_RW, 2, 300, 60), runwalk(N_LONG, 6, 360, 60))
wk(14, 4, runwalk(N_RW, 3, 300, 60, strides=True, drills=True), runwalk(N_RW, 3, 240, 60), runwalk(N_LONG, 5, 480, 60))
# W15 is the light week because of the 42 km road ride on Sun 14 Mar: no Saturday run. W16 resumes the build.
wk(15, 4, runwalk(N_REC, 3, 300, 60), runwalk(N_REC, 3, 300, 60), None)
wk(16, 4, runwalk(N_RW, 3, 300, 60), runwalk(N_RW, 3, 300, 60), runwalk(N_LONG, 5, 540, 60))
# Block 5: Build 2 (longest time on feet)
wk(17, 5, runwalk(N_RW, 3, 360, 60, strides=True, drills=True), runwalk(N_RW, 3, 300, 60), runwalk(N_LONG, 5, 600, 60))
wk(18, 5, runwalk(N_RW, 3, 360, 60, strides=True, drills=True), runwalk(N_RW, 3, 360, 60), runwalk(N_LONG, 6, 540, 60))
wk(19, 5, runwalk(N_RW, 3, 480, 60, strides=True), runwalk(N_RW, 3, 300, 60), runwalk(N_LONG, 6, 600, 60))
# Block 6: taper and the 10K (Tuesday of week 22)
wk(20, 6, runwalk(N_TAPER, 3, 360, 60, strides=True), runwalk(N_TAPER, 3, 300, 60), runwalk(N_TAPER, 5, 360, 60))
wk(21, 6, runwalk(N_TAPER, 3, 360, 60, strides=True), runwalk(N_TAPER, 2, 360, 60), runwalk(N_TAPER, 2, 300, 60))
wk(22, 6, race(N_10K, 16, 300, 60, 75), None, None)

BLOCKS = {
    1: ("base1", "Block 1 - Base 1 (wk 1-4): impact tolerance and habit; run/walk with HR cap."),
    2: ("base2", "Block 2 - Base 2 (wk 5-8): longer run segments, first strides."),
    3: ("base3", "Block 3 - Base 3 (wk 9-12): 5-min segments; practice trail 5K Sat 6 Feb 2027."),
    4: ("build1", "Block 4 - Build 1 (wk 13-16): longer segments, 1-min walks, long sessions to ~7 km."),
    5: ("build2-peak", "Block 5 - Build 2 (wk 17-19): long sessions to ~9 km."),
    6: ("race", "Block 6 - Taper and trail 10K (wk 20-22): Tue 27 Apr 2027."),
}

OUT.mkdir(parents=True, exist_ok=True)
# Runs that were dropped or swapped for another session; they are left out of
# the block files so re-pushing a block doesn't bring them back.
SKIPPED = {
    date(2026, 11, 24): "W1 Tue: couldn't run, replaced by an easy bike ride (plans/adhoc.yaml)",
    date(2026, 12, 5): "W2 Sat: tired, HRV 26 (60-day mean 43) after a social; long run moved to Sun 6 Dec (plans/adhoc.yaml)",
    date(2026, 12, 22): "W5 Tue: tired after work, headache; run moved to Wed 23 Dec (plans/adhoc.yaml)",
    date(2026, 12, 24): "W5 Thu: dropped (agreed 22 Dec) so Christmas stays a rest day; Wed walk moved to Thu 24",
    date(2026, 12, 26): "W5 Sat: tired; long run moved to Sun 27 Dec (plans/adhoc.yaml)",
}

totals = []
for b, (slug, title) in BLOCKS.items():
    lines = [f"# 10K plan - {title}",
             "# Push: venv\\Scripts\\python.exe pipeline\\push_workouts.py plans\\10k\\" + f"{b}-{slug}.yaml",
             f"plan: 10k-{slug}", "workouts:"]
    for n, block, sessions in W:
        if block != b:
            continue
        monday = week_monday(n)
        run_min = 0
        for offset, day, (desc, rmin) in sessions:
            if monday + timedelta(days=offset) in SKIPPED:
                continue
            run_min += rmin
            first = desc.split("\n")[0]
            if first.startswith("Trail 10K"):
                kind = "Trail 10K finish"
            elif first.startswith("Trail 5K"):
                kind = "Trail 5K practice race"
            elif day == "Sat" and not first.startswith("Taper"):
                kind = "Long run/walk"
            else:
                kind = "Run/walk"
            if "Drills" in desc:
                kind = "Drills + " + kind.lower()
            if "Strides" in desc and day != "Sat":
                kind += " + strides"
            if first.startswith("Recovery"):
                kind += " (recovery wk)"
            lines.append(f"  - date: {(monday + timedelta(days=offset)).isoformat()}")
            # Weekday and date first: on the watch the names are truncated, and
            # "10K W4 Tue ..." / "10K W4 Sat ..." looked alike (wrong workout loaded 15 Dec 2026).
            when = monday + timedelta(days=offset)
            lines.append(f"    name: \"{day} {when.day} {when:%b} - 10K W{n} {kind}\"")
            lines.append("    description: |")
            lines += ["      " + l if l else "" for l in desc.rstrip("\n").split("\n")]
        totals.append((n, b, round(run_min)))
    (OUT / f"{b}-{slug}.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")

prev = None
for n, b, m in totals:
    chg = f"{(m - prev) / prev * 100:+.0f}%" if prev else ""
    print(f"W{n:>2} B{b} run-min {m:>3} {chg}")
    prev = m
