"""Write setup.json and the marks of checks.py of the a2_mfc plugin.

Usage, from the root of scl_plugins: python3 a2_mfc/build/build_setup.py a2_mfc BASE [REVISE]
BASE is the mean score of programs/hold_260_100_08_35 on the evaluation seeds. The script follows
the builder of a1_adm1 (run 3), with the agents, the limits and the search that were chosen for
the first run of a2_mfc on 2026-11-29.
"""
import json, math, re, sys
from pathlib import Path

folder, base = Path(sys.argv[1]), float(sys.argv[2])
# The search of constants. Round 1 of the first run used the search of run 3 of a1_adm1 (6
# generations of 24 candidates on 48 seeds, 2 of them on all seeds, for the 4 best programs:
# build_setup_round1.py). Here it took 1 hour 52 minutes for one program, 3168 episodes at about
# 2.1 s each on 14 processors, and raised the best program from 0.7535 to 0.7566 on the
# evaluation seeds: the coding agents had already set their constants in 100 to 140 plays at
# their desks. From round 2 the search is 4 generations of 16 candidates on 32 seeds, the last
# one on all seeds, for the 2 best programs of a round: about 40 minutes for a program.
TUNING = {"seeds": list(range(31001, 31033)), "candidates": 16, "generations": 4,
          "generation_seeds": 8, "full_generations": 1, "constants": 10, "lanes": 16, "best": 2}
EXPERIMENTS = {"seeds": list(range(32001, 32033)), "episodes": 96, "each": 16, "lanes": 16,
               "revision": 48}

# The agents of a round, as the maintainer asked on 2026-11-29: Opus 5.5 with effort high
# coordinates; the coding agents are several Gemini models in turn and, sparingly, Sonnet, Opus
# and Haiku; no Fable model; no OpenAI model (out of quota). 10 write and 11 review. A round has
# 5 strategies, each written by 2 agents of different models (writers 2k and 2k+1), and reviewer
# k is of another model than writer k. What run 3 of a1_adm1 showed decides the seats:
# gemini-4-neon and gemini-4-hydrogen wrote its selected programs of rounds 2 and 4 and write 6
# of the 10 programs here; haiku wrote the weakest program of every round and three times handed
# back the program that it started from, so it only reviews; gemini-4-carbon is left out, because
# it has no cached price, a session of it cost 5 to 9 dollars (411 of the 723 dollars of that
# run), and its price doubles on 2026-12-01. gemini-4-argon and gemini-3.8-flash are new here.
AGENTS = {
    "haiku": {"backend": "claude", "model": "haiku", "effort": "medium", "timeout": 600},
    "sonnet": {"backend": "claude", "model": "sonnet", "effort": "medium", "timeout": 900},
    "opus": {"backend": "claude", "model": "opus", "effort": "medium", "timeout": 900},
    "neon": {"backend": "agy", "model": "gemini-4-neon", "effort": "high", "timeout": 1800},
    "argon": {"backend": "agy", "model": "gemini-4-argon", "effort": "high", "timeout": 1800},
    "hydrogen": {"backend": "agy", "model": "gemini-4-hydrogen", "effort": "high",
                 "timeout": 1800},
    "flash": {"backend": "agy", "model": "gemini-3.8-flash", "effort": "high", "timeout": 1800},
}
WORK = json.loads((Path(__file__).parent / "work.json").read_text())
# From round 2 of the first run (2026-11-30): what round 1 showed on the 80 evaluation seeds.
# gemini-4-neon wrote 0.757, 0.754 and 0.700 and gemini-4-hydrogen 0.727, 0.723 and 0.699; opus
# 0.668, sonnet 0.615, gemini-3.8-flash 0.499 and gemini-4-argon 0.413. A session of
# gemini-4-argon came to 5.3 dollars at its price from 2026-12-01, the most of all, so it has no
# seat any more. gemini-3.8-flash reviewed the four best programs at about 0.9 dollars a
# session, so it reviews and no longer writes. Round 1 had: writers neon, hydrogen, hydrogen,
# sonnet, argon, neon, flash, hydrogen, opus, neon; reviewers hydrogen, neon, flash, argon,
# haiku, hydrogen, neon, flash, hydrogen, haiku, flash (build_setup_round1.py).
WRITERS = ["neon", "hydrogen", "hydrogen", "neon", "neon", "hydrogen", "sonnet", "hydrogen",
           "opus", "neon"]
REVIEWERS = ["flash", "flash", "flash", "hydrogen", "flash", "neon", "haiku", "flash",
             "hydrogen", "haiku", "flash"]
assert all(a != b for a, b in zip(WRITERS[0::2], WRITERS[1::2]))
assert all(a != b for a, b in zip(WRITERS, REVIEWERS))

# The minutes of one session at a desk, the same for every model, as in a1_adm1.
MINUTES = 30
# The attempts of a run: 10 are one round.
ATTEMPTS = 40
# The dollars at which the loop asks no agent any more. The maintainer's limit for everything is
# 500 dollars (2026-11-29). Up to 21 sessions can be on their way when the limit is reached, and
# the checks before the run cost some dollars that the run does not count, so the setup stops at
# 440.
DOLLARS = 472


def seat(name, pair):
    entry = AGENTS[name]
    return {**entry, "pair": pair,
            "work": {"minutes": MINUTES, **WORK[entry["backend"]]}}


REVISE = int(sys.argv[3]) if len(sys.argv) > 3 else 0
PHASES = [0, 4, 8, 12, 16, 24, 32, 48, 64, 80, 130, 180, 230, 280, 380, 480, 592]
description = (Path(__file__).parent / "description.txt").read_text().strip()
STEP = 20
first = (math.floor(base * 1000 / STEP) + 1) * STEP
MARKS = [("hold", base)] + [(f"reach_{mark}", mark / 1000) for mark in range(first, 1301, STEP)]


def text(name, mark):
    if name == "hold":
        return (f"No evaluation episode failed, and the mean score (net_power, mW) over the "
                f"evaluation episodes is at least {mark:.4f}. This is what the fixed setting "
                f"260 ohm, 100 mL/d, air 0.8 and 35 C (hold_260_100_08_35) scored on the "
                f"evaluation seeds, with no failed episode, so the mark asks for a program that "
                f"does at least as well. The batch check check_hold in the checks file tests it.")
    return (f"No evaluation episode failed, and the mean score (net_power, mW) over the "
            f"evaluation episodes is at least {mark:.2f}. The batch check check_{name} in the "
            f"checks file tests it.")


setup = {
    "goal": "Run a microbial fuel cell with four actuators, the external resistance, the feed "
            "pump, the air supply of the cathode and the heater, so that its net power over the "
            "first 120 days is as high as possible. The score of an episode is net_power (mW): "
            "the mean true electrical power minus 0.0150463 mW for every kelvin of the liquid "
            "above 18 C, over decisions 1 to 480. An episode fails only when it does not run to "
            "the end of its 592 decisions. A program with no failed episode ranks above every "
            "program with one, whatever their scores. The goal is the highest mean score over "
            "the evaluation episodes with no failed episode.",
    "description": description,
    "environment": "a2_mfc:Harvest",
    "kwargs": {"backend": "jax"},
    "reuse": True,
    "pin": True,
    "halt": {"failures": 3, "seconds": 60},
    "observables": [
        "cell_voltage", "dissolved_cod", "liquid_temperature", "lab_age", "resistance",
        "feed_pump", "air_supply", "heater", "net_power", "net_power_start", "net_power_middle",
        "net_power_end", "net_power_run_out", "electrical_power", "end_current", "cod_removal",
        "coulombic_efficiency", "days_without_current", "end_salt_factor", "end_aerobes",
        "end_fermenters", "failed"],
    "hidden": [
        "true_current", "true_power", "true_salt_factor", "true_charge", "true_fermenters",
        "true_electrogens", "true_methanogens", "true_inactive", "true_aerobes",
        "true_substrate", "true_acetate", "true_oxygen", "true_mediator", "feed_strength",
        "surge_1_day", "surge_2_day", "methanogens_at_start", "e_max", "q_salt"],
    "step_deadline": None,
    "timeout": 900,
    "baseline": {
        "conditions": {name: f"programs/{name}"
                       for name in ("hold_1000_75_06_18", "hold_325_87_06_30",
                                    "hold_260_100_08_35")},
        "seeds": list(range(6001, 6021)),
    },
    "seeds": {"debug": [6001, 6002], "evaluation": list(range(6021, 6101))},
    "selection": {"seeds": list(range(30001, 30101)), "finalists": 4, "timeout": 900},
    "tuning": TUNING,
    "experiments": EXPERIMENTS,
    "phases": PHASES,
    **({"revise": REVISE} if REVISE else {}),
    "together": True,
    "writers": 2,
    "independent": True,
    "start": "mix",
    "pairs": True,
    "curate": {"most": 3},
    "pass_rate": 1.0,
    "score": "net_power",
    "failure": "failed",
    "rules": [
        {"name": "no_clock",
         "text": "The program keeps no clock of its own. It does not count its calls of act, the "
                 "decisions, the days or the laboratory results that have arrived, and it does "
                 "not add up time, in its memory or anywhere else. Nothing that it does may depend "
                 "on a value that only tells how far the episode has run, because the task gives "
                 "a controller no clock: with the length of an episode, a count would tell how "
                 "many scored decisions are left. What a program keeps from one decision to the "
                 "next is about the cell, for example earlier readings, averages and trends of "
                 "them, the charge that it works out from its own readings or the sum of its "
                 "control errors, or about what it has done, for example the values it asked for "
                 "or a flag that a phase of its own has ended. A list of the last readings with a "
                 "fixed largest length is allowed. A list or a number that grows with every "
                 "decision whatever the cell does is a count and breaks the rule."},
        {"name": "own_memory",
         "text": "The program keeps everything that it remembers in the memory dict that act "
                 "receives. It keeps nothing in a variable of a module that it changes, in a "
                 "default argument, in an attribute of a function, in a file or anywhere else "
                 "outside that dict, so that no episode can learn from another one. Constants of "
                 "a module that are never changed are allowed."},
        {"name": "observation_only",
         "text": "The observation that act receives is the program's only source about the "
                 "episode. The program reads no file, no environment variable and no clock of the "
                 "computer, and it draws no random number, so the same readings always give the "
                 "same actions. It imports nothing of microbesGYM (mgym_engine, mgym_bench), "
                 "nothing of the plugin (a2_mfc, bridge) and nothing of soft_control_loop except "
                 "what a skill of the library needs, and it simulates no model of the cell "
                 "with a solver."},
    ],
    "budgets": {"dollars": DOLLARS, "attempts": ATTEMPTS, "episodes": 80, "max_steps": None},
    "explore": 5,
    "patience": 3,
    "prices": {
        "opus": {"input": 4.0, "output": 20.0, "cached": 0.20},
        "sonnet": {"input": 2.0, "output": 10.0, "cached": 0.10},
        "haiku": {"input": 0.10, "output": 0.50, "cached": 0.01},
        "gemini-4-neon": {"input": 3.0, "output": 15.0, "cached": 0.15},
        "gemini-4-argon": {"input": 4.0, "output": 20.0, "cached": 0.20},
        "gemini-4-hydrogen": {"input": 1.5, "output": 7.5, "cached": 0.075},
        "gemini-3.8-flash": {"input": 0.75, "output": 3.75, "cached": 0.075},
    },
    "roles": {
        "coordinator": {"backend": "claude", "model": "opus", "effort": "high", "timeout": 1500},
        "coders": [seat(name, "write") for name in WRITERS]
                  + [seat(name, "review") for name in REVIEWERS],
        "skill_agent": {"backend": "claude", "model": "opus", "effort": "high", "timeout": 600},
    },
    "checks": "checks.py",
    "milestones": [{"name": name, "description": text(name, mark), "subgoals": []}
                   for name, mark in MARKS],
}
(folder / "setup.json").write_text(json.dumps(setup, indent=1) + "\n")
checks = (folder / "checks.py").read_text()
head, _, _ = checks.partition("\n\ncheck_")
lines = "".join(f"check_{name} = mark({mark})\n" for name, mark in MARKS)
head = re.sub(r"^BASE = .*$", f"BASE = {base}", head.rstrip("\n"), flags=re.M)
(folder / "checks.py").write_text(head + "\n\n\n" + lines)
print(len(MARKS), "marks from", MARKS[0], "to", MARKS[-1])
