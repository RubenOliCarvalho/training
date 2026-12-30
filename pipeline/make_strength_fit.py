"""Build strength workouts as Garmin .fit files with rep counts, exercise names and weights.

intervals.icu drops rep-based steps when it uploads to Garmin (forum reports, Sep-Nov 2026),
so these files are copied over USB into the watch's GARMIN/NewFiles folder instead. They show
under the watch's Workouts, not on its calendar.

The watch takes exercise names from exercise_title messages at the end of the file, keyed by
category + exercise number. Without them it shows "Go" (seen on the FR165, 30 Dec 2026; layout
copied from Garmin Connect's own workouts). Both sides of an exercise share one key, so they
share one title: do the right side first, then the left.

Run: venv\\Scripts\\python.exe pipeline\\make_strength_fit.py [--sets 1]
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path

from garmin_fit_sdk import Decoder, Encoder, Profile, Stream

OUT = Path(__file__).resolve().parent.parent / "plans" / "fit" / "strength"
REST = 40  # seconds
T = Profile["types"]


def code(enum, name):
    """Garmin's number for a name in the SDK profile; fails loudly if it doesn't exist."""
    return int(next(k for k, v in T[enum].items() if v == name))


# (title on the watch, category, Garmin exercise, reps, seconds, kg, rest after)
# Exactly one of reps / seconds is set. Garmin has no exact match for every movement,
# so the title carries our own name. Same category + exercise = same title.
SESSIONS = {
    "Strength A": [
        ("Squat to chair", "squat", "squat", 10, None, None, True),
        ("Split squat R, L", "squat", "dumbbell_split_squat", 8, None, None, False),
        ("Split squat R, L", "squat", "dumbbell_split_squat", 8, None, None, True),
        ("Glute bridge", "hip_raise", "glute_bridge", 12, None, None, True),
        ("Row R, L", "row", "dumbbell_row", 10, None, 5, False),
        ("Row R, L", "row", "dumbbell_row", 10, None, 5, True),
        ("Calf raise", "calf_raise", "standing_calf_raise", 12, None, None, True),
        ("Bird dog 6/side", "hip_stability", "quadruped", 12, None, None, True),
    ],
    "Strength B": [
        ("Step-up R, L", "squat", "step_up", 8, None, None, False),
        ("Step-up R, L", "squat", "step_up", 8, None, None, True),
        ("Hip hinge", "deadlift", "romanian_deadlift", 10, None, None, True),
        ("Incline push-up", "push_up", "incline_push_up", 8, None, None, True),
        ("Calf raise", "calf_raise", "standing_calf_raise", 12, None, None, True),
        ("Side plank R, L", "plank", "side_plank", None, 20, None, False),
        ("Side plank R, L", "plank", "side_plank", None, 20, None, True),
    ],
}


def steps_for(exercises, sets):
    steps = [{"duration_type": "time", "duration_value": 180_000,
              "target_type": "open", "intensity": "warmup"}]
    for s in range(sets):
        for i, (label, category, exercise, reps, secs, kg, rest) in enumerate(exercises):
            step = {"target_type": "open", "intensity": "active",
                    "duration_type": "reps" if reps else "time",
                    "duration_value": reps if reps else secs * 1000,
                    "exercise_category": category,
                    "exercise_name": code(f"{category}_exercise_name", exercise)}
            if kg:
                step |= {"exercise_weight": kg, "weight_display_unit": "kilogram"}
            steps.append(step)
            last = s == sets - 1 and i == len(exercises) - 1
            if rest and not last:
                steps.append({"duration_type": "time", "duration_value": REST * 1000,
                              "target_type": "open", "intensity": "rest"})
    return steps


def titles_for(exercises):
    """{(category, exercise number): title}; fails if one exercise has two titles."""
    titles = {}
    for label, category, exercise, *_ in exercises:
        key = (category, code(f"{category}_exercise_name", exercise))
        assert titles.setdefault(key, label) == label, f"two titles for {key}"
    return titles


def write(name, exercises, sets):
    steps = steps_for(exercises, sets)
    titles = titles_for(exercises)
    title = f"{name} {sets} set{'s' if sets > 1 else ''}"
    encoder = Encoder()
    nums = Profile["mesg_num"]
    encoder.on_mesg(nums["FILE_ID"], {
        "type": "workout", "manufacturer": "development", "product": 0,
        "serial_number": sum(map(ord, title)), "time_created": datetime.now(timezone.utc)})
    encoder.on_mesg(nums["WORKOUT"], {
        "wkt_name": title, "sport": "training", "sub_sport": "strength_training", "num_valid_steps": len(steps)})
    for i, step in enumerate(steps):
        encoder.on_mesg(nums["WORKOUT_STEP"], {"message_index": i, **step})
    for i, ((category, number), label) in enumerate(titles.items()):
        encoder.on_mesg(nums["EXERCISE_TITLE"], {
            "message_index": i, "exercise_category": category, "exercise_name": number, "wkt_step_name": label})
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{title.replace(' ', '_')}.fit"
    path.write_bytes(encoder.close())

    # Read it back: a broken file would be silently ignored by the watch.
    decoder = Decoder(Stream.from_file(str(path)))
    assert decoder.check_integrity(), path
    messages, errors = Decoder(Stream.from_file(str(path))).read()
    assert not errors and len(messages["workout_step_mesgs"]) == len(steps), errors
    read_titles = {(m["exercise_category"], m["exercise_name"]): m["wkt_step_name"] for m in messages["exercise_title_mesgs"]}
    assert read_titles == titles, read_titles
    print(f"\n{path}  ({len(steps)} steps)")
    for m in messages["workout_step_mesgs"]:
        amount = f"{m['duration_reps']} reps" if m["duration_type"] == "reps" else f"{m['duration_time']:.0f} s"
        weight = f"  {m['exercise_weight']:g} kg" if m.get("exercise_weight") else ""
        label = read_titles.get((m.get("exercise_category"), m.get("exercise_name")), m["intensity"])
        print(f"  {label:<18} {amount:<8}{weight}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sets", type=int, default=1)
    args = parser.parse_args()
    for session, exercises in SESSIONS.items():
        write(session, exercises, args.sets)
