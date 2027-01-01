"""Generate the 16-week cycling plan as one YAML file per block.

Method: Joe Friel's periodization (Preparation -> Base, 3 load weeks + 1 recovery
week, abilities added in order: aerobic endurance -> force -> muscular endurance)
with Chris Carmichael's (CTS) workout set: EnduranceMiles, FastPedal, Tempo,
SteadyState. Carmichael's Time-Crunched program is intensity-heavy and assumes
a base, so it is NOT used here; this is a slow start for an unfit rider.

Goal (1 Jan 2027): finish a 42 km road event on Sun 14 Mar 2027 (wk 15).
Indoor rides <= 60 min, Wahoo KICKR Core in ERG controlled by the Edge 830.
Targets are % of FTP so they rescale when FTP is updated in intervals.icu.
CTS defines its ranges against the CTS field test (8-min efforts), not FTP; the
mapping to %FTP below is a conservative approximation (UNVERIFIED):
  EnduranceMiles 58-67%, FastPedal ~58% at 100-110 rpm, Tempo 76-80%.
No SteadyState (88%) or low-cadence force work in this plan since 1 Jan 2027.

  Block 1 (wk 1-4)  Preparation: EnduranceMiles + FastPedal only, 35-50 min.
  Block 2 (wk 5-8)  Base 1/2: + Tempo (Wed, from wk 7); Monday is home strength from wk 6.
  Block 3 (wk 9-12) Base 3: tempo minutes grow (Wed); no Friday ride before the 5K race (wk 10).
  Block 4 (wk 13-16) Build: longest outdoor rides, then the 42 km event.
From wk 7 the second ride is an outdoor long ride on Sunday (60 -> 120 min); Friday is a rest day.
Ramp FTP tests: wk 1 Mon (done 23 Nov 2026, FTP 181), wk 8 Fri, wk 12 Fri.

Run: venv\\Scripts\\python.exe plans\\cycling\\generate_plan.py   (overwrites the block YAMLs)
"""
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent
START_MONDAY = date(2026, 11, 23)

# Weeks from REPEAT_FROM on start one week later: W5 (21-27 Dec 2026) had 1 of 3 runs and no
# bike, so 28 Dec - 3 Jan repeats an easier W5 (plans/adhoc.yaml) and W6 starts Mon 4 Jan 2027.
REPEAT_FROM = 6


def week_monday(n):
    return START_MONDAY + timedelta(weeks=n - 1 + (1 if n >= REPEAT_FROM else 0))

# No ramps (16 Dec 2026): the Edge 830 in ERG does not follow ramp steps (power stayed flat
# or fell, ending 13-29 W below the ramp's end on 5 rides). Short steady steps instead,
# same total time and roughly the same average.
WU = "Warmup\n- Warm up 4m 50% 90rpm\n- Warm up 3m 55% 90rpm\n- Warm up 3m 62% 90rpm\n"
CD = "Cooldown\n- Cool down 3m 55% 85rpm\n- Cool down 2m 45% 85rpm\n"


def d(sec):
    return f"{sec // 60}m" if sec % 60 == 0 else f"{sec}s"


def endurance(minutes, pct=65):
    return f"- Endurance {minutes}m {pct}% 85-95rpm\n"


def fastpedal(reps, on_min, off_min):
    return f"FastPedal {reps}x\n- FastPedal {on_min}m 58% 100-110rpm\n- Easy {off_min}m 55% 85-90rpm\n"


def force(reps, on_min, pct, rpm, off_min):
    return f"Force {reps}x\n- Climb {on_min}m {pct}% {rpm}rpm\n- Easy {off_min}m 55% 90rpm\n"


def intervals(label, reps, on_min, pct, off_min, rpm="85-95rpm"):
    return f"{label} {reps}x\n- {label} {on_min}m {pct}% {rpm}\n- Easy {off_min}m 55% 90rpm\n"


def session(note, *blocks):
    return "\n".join([note + "\n", WU, *blocks, CD])


RAMP_TEST = "\n".join([
    "FTP ramp test. ERG holds each step; ride until you can no longer hold the watts at a steady cadence, then stop. "
    "FTP = 75% of the last FULL minute you completed (e.g. last full step 190 W -> FTP 142 W). "
    "Send Claude the result: FTP gets updated in intervals.icu (and on the Edge) and the plan rescales.\n",
    WU + "- Easy 3m 50% 90rpm\n",
    "Ramp test\n" + "".join(f"- Ramp 1m {w}w\n" for w in range(70, 326, 15)),
    "Cooldown\n- Cool down 10m 45% 85rpm\n",
])

N_END = ("Aerobic endurance (EnduranceMiles): conversational, steady; you could ride like this for hours. "
         "Ride to power: hold the target watts and keep it smooth. Full sentences should stay comfortable; if not, lower the target 10 W. "
         "FastPedal: high cadence, smooth and quiet upper body, no bouncing.")
N_FORCE = ("Force (seated climbing): low cadence, high torque. Stay seated, steady pedal stroke; "
           "stop a rep if knees complain.")
N_TEMPO = "Tempo: comfortably hard, steady breathing, you can speak in short sentences."
N_SS = ("SteadyState: hard but controlled, even power for the whole interval; "
        "this builds the power you can hold on long climbs.")
N_REC = "Recovery week: easy riding only, let the last three weeks sink in."

PLAN = []  # (week, block, mon, wed, fri)
def wk(n, b, mon, wed, fri, sun=None):
    PLAN.append((n, b, mon, wed, fri, sun))


def outdoor(minutes):
    """Easy outdoor ride, steered by power on the road (no ERG, no fixed cadence)."""
    return (f"Long easy ride outdoors: average up to ~120 W, climbs under ~150 W, full sentences comfortable. "
            f"Gear down early on climbs, pedal lightly downhill. Drink regularly and eat during rides over 75 min.\n\n"
            f"- Ride {minutes}m 60-66%\n")


EVENT_42K = ("Road 42K event: finishing is the goal. Start easier than feels necessary, climbs under ~150 W where the "
             "gradient allows, eat and drink early. The step is an estimate: stop at the finish.\n\n- Ride 150m 60-70%\n")

TEMPO_FINISH = "- Tempo finish {}m 78% 85-95rpm\n"

# Block 1 - Preparation: aerobic endurance and pedalling skill only
wk(1, 1, RAMP_TEST,
   session(N_END, endurance(12, 62), fastpedal(3, 1, 2)),
   session(N_END, endurance(25, 62)))
wk(2, 1, session(N_END, endurance(15, 62), fastpedal(4, 1, 2), endurance(3)),
   session(N_END, endurance(25, 63)),
   session(N_END, endurance(30, 63)))
wk(3, 1, session(N_END, endurance(15, 63), fastpedal(4, 2, 3)),
   session(N_END, endurance(30, 65)),
   session(N_END, endurance(35, 65)))
wk(4, 1, session(N_REC, endurance(15, 58)),
   session(N_REC, endurance(15, 58), fastpedal(3, 1, 2)),
   session(N_REC, endurance(20, 60)))
# Block 2 - Base 1/2: tempo (Wed), home strength instead of a Monday ride from wk 6
wk(5, 2, session(N_END, endurance(15, 65), fastpedal(4, 2, 3), endurance(5)),
   session(N_TEMPO, endurance(10), intervals("Tempo", 2, 8, 78, 4), endurance(5)),
   session(N_END, endurance(40, 65)))
# W6-W8 changed 30 Dec 2026: no low-cadence force (weak evidence); Monday (None) is a home strength
# session instead. W6 is easy because the W5 rides were missed; tempo starts in W7.
wk(6, 2, None,
   session(N_END, endurance(30, 62)),
   session(N_END, endurance(30, 65)))
wk(7, 2, None,
   session(N_TEMPO, endurance(10), intervals("Tempo", 2, 8, 78, 4), endurance(5)),
   None, outdoor(60))
wk(8, 2, None,
   session(N_REC, endurance(15, 58), fastpedal(3, 1, 2)),
   RAMP_TEST)
# Block 3 - Base 3, rebuilt 1 Jan 2027: one tempo ride per week, easy bike in the 5K race week (wk 10)
wk(9, 3, None,
   session(N_TEMPO, endurance(8), intervals("Tempo", 2, 10, 78, 4), endurance(5)),
   None, outdoor(75))
wk(10, 3, None,
   session(N_END, endurance(25, 62)),
   None)
wk(11, 3, None,
   session(N_TEMPO, endurance(5), intervals("Tempo", 3, 8, 78, 4)),
   None, outdoor(90))
wk(12, 3, None,
   session(N_REC, endurance(15, 58), fastpedal(3, 1, 2)),
   RAMP_TEST, outdoor(60))
# Block 4 - Build: longest outdoor rides, 42 km event on Sun 14 Mar, then an easy week
wk(13, 4, None,
   session(N_TEMPO, endurance(5), intervals("Tempo", 3, 8, 78, 4)),
   None, outdoor(105))
wk(14, 4, None,
   session(N_TEMPO, endurance(5), intervals("Tempo", 2, 12, 78, 5)),
   None, outdoor(120))
wk(15, 4, None, session(N_REC, endurance(20, 58)), None, EVENT_42K)
wk(16, 4, None, session(N_REC, endurance(20, 58)), None)

BLOCKS = {1: "base1", 2: "base2", 3: "base3", 4: "build"}

# Planned rides that were moved or dropped. They are left out of the block files
# so re-pushing a block doesn't recreate them; replacements live in plans/adhoc.yaml.
SKIPPED = {
    date(2026, 11, 27): "W1 Fri: kids party at home, ride moved to Sun 29 Nov (plans/adhoc.yaml)",
    date(2026, 11, 30): "W2 Mon: replaced by a 30-min recovery spin (plans/adhoc.yaml); 6 of 7 days trained and Sun's hilly ride was ~2x planned load",
    date(2026, 12, 4): "W2 Fri: rest day (agreed 2 Dec) to avoid 8 consecutive training days (Sat 28 Nov - Sat 5 Dec); legs heavy",
    date(2026, 12, 7): "W3 Mon: can't cycle this week (agreed 5 Dec); not rescheduled",
    date(2026, 12, 9): "W3 Wed: can't cycle this week (agreed 5 Dec); not rescheduled",
    date(2026, 12, 14): "W4 Mon: rest day (agreed 11 Dec) after the extra Sun 13 Dec road ride (plans/adhoc.yaml), to stay within 6 consecutive days",
    date(2026, 12, 21): "W5 Mon: no bike 20-26 Dec; replaced by a brisk walk (plans/adhoc.yaml)",
    date(2026, 12, 23): "W5 Wed: no bike 20-26 Dec; replaced by a brisk walk (plans/adhoc.yaml)",
    date(2026, 12, 25): "W5 Fri: no bike 20-26 Dec; rest day",
}


def kind(desc):
    first = desc.split("\n")[0]
    for key, label in (("FTP ramp test", "FTP ramp test"), ("Long easy", "Long easy ride"), ("Road 42K", "Road 42K event"), ("Recovery", "Recovery ride"), ("SteadyState:", "SteadyState"),
                       ("Tempo:", "Tempo"), ("Force", "Force / climbing"), ("Aerobic", "Endurance")):
        if first.startswith(key):
            if key == "Aerobic":
                if "\nFastPedal " in desc:
                    label += " + FastPedal"
                elif "Tempo finish" in desc:
                    label += " + tempo finish"
            return label
    return "Ride"


def minutes(desc):
    total = 0
    reps = 1
    for line in desc.split("\n"):
        if line.rstrip().endswith("x") and not line.startswith("-"):
            reps = int(line.rstrip().split()[-1][:-1])
            continue
        if line.startswith("- "):
            tok = [t for t in line.split() if t[-1] in "ms" and t[:-1].isdigit()]
            if tok:
                t = tok[0]
                total += (int(t[:-1]) * (60 if t.endswith("m") else 1)) * reps
        elif not line.strip():
            reps = 1
    return total / 60


if __name__ == "__main__":
    for b, slug in BLOCKS.items():
        lines = [f"# Cycling plan (Friel base) - block {b} ({slug}). Generated by plans/cycling/generate_plan.py",
                 f"# Push: venv\\Scripts\\python.exe pipeline\\push_workouts.py plans\\cycling\\{b}-{slug}.yaml",
                 f"plan: bike-{slug}", "workouts:"]
        for n, block, *days in PLAN:
            if block != b:
                continue
            monday = week_monday(n)
            week_min = 0
            for offset, day, desc in zip((0, 2, 4, 6), ("Mon", "Wed", "Fri", "Sun"), days):
                if desc is None:  # no ride planned that day
                    continue
                if monday + timedelta(days=offset) in SKIPPED:
                    print(f"W{n:>2} {day}  skipped: {SKIPPED[monday + timedelta(days=offset)]}")
                    continue
                m = minutes(desc)
                week_min += m
                assert m <= 61 or day == "Sun" or "ramp test" in desc.lower(), (n, day, m)
                lines += [f"  - date: {(monday + timedelta(days=offset)).isoformat()}",
                          # Weekday and date first, so the right workout is easy to pick on the device.
                          f"    name: \"{day} {(monday + timedelta(days=offset)).day} {(monday + timedelta(days=offset)):%b} - Bike W{n} {kind(desc)}\"",
                          f"    type: {'Ride' if day == 'Sun' else 'VirtualRide'}",
                          "    description: |"]
                lines += ["      " + l if l else "" for l in desc.rstrip("\n").split("\n")]
                print(f"W{n:>2} {day} {m:4.0f} min  {kind(desc)}")
            print(f"     week total {week_min:.0f} min")
        (OUT / f"{b}-{slug}.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")
