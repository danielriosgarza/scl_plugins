"""Write setup.json and the marks of checks.py of the a3_syntgut plugin.

Usage, from the root of scl_plugins:
    python3 a3_syntgut/build/build_setup.py a3_syntgut BASE [REVISE [DOLLARS [SEATS]]]
SEATS is "round1" (the default) or "round2", the seats of that round of the first run.
BASE is the mean score of programs/hold_reference on the evaluation seeds. The script follows the
builder of a2_mfc (its rounds 2 to 4), with the agents, the limits and the search that the first
run of a2_mfc ended with, as the maintainer asked for the first run of a3_syntgut on 2026-12-01.
"""
import json, math, re, sys
from pathlib import Path

folder, base = Path(sys.argv[1]), float(sys.argv[2])
# The search of constants, as in rounds 2 to 4 of the first run of a2_mfc: 4 generations of 16
# candidates on 32 seeds, the last one on all seeds, for the 2 best programs of a round. An
# episode here costs about as much computer time as one of a2_mfc (16 lanes of 2400 decisions in
# about 110 s on one processor, there 16 lanes of 592 decisions in about 96 s).
TUNING = {"seeds": list(range(31001, 31033)), "candidates": 16, "generations": 4,
          "generation_seeds": 8, "full_generations": 1, "constants": 10, "lanes": 16, "best": 2}
EXPERIMENTS = {"seeds": list(range(32001, 32033)), "episodes": 96, "each": 16, "lanes": 16,
               "revision": 48}

# The agents of a round, as the maintainer asked on 2026-12-01 in five messages. 12:04: Opus 5.5
# with effort high coordinates; the coding agents are several Gemini models in turn and Sonnet,
# Opus and Haiku, sparingly with Claude (his weekly plan); no Fable model; no OpenAI model (out
# of quota). 12:25, after he read that gemini-3.8-flash is no longer offered: "only use carbon,
# hydrogen, and neon". 12:33: "use neon extra high and hydrogen extra high too". 12:34: "why
# are you not using sonnet?", and 12:36, when I had put the Claude tool's Sonnet, Opus and
# Haiku back: "no. from Google". So every coding agent runs through Google's tool (agy), which
# since that day offers gemini-4-neon, gemini-4-hydrogen and gemini-4-carbon at several
# efforts and Claude Sonnet 5.5 and Opus 5.5 (gemini-3.8-flash and gemini-4-argon are gone from
# it), and none runs through the Claude tool and his plan. Opus 5.5 with effort high
# coordinates and curates the skills through the Claude tool, as in a1_adm1 and a2_mfc.
# 10 write and 11 review.
# Writers: 3 gemini-4-neon (2 at effort xhigh) and 4 gemini-4-hydrogen (2 at xhigh), the two
# models that wrote every selected program of a1_adm1 (run 3) and of a2_mfc; 1 gemini-4-carbon;
# 2 Sonnet 5.5 from Google at effort high. A session of carbon cost about 8.5 dollars in run 3
# of a1_adm1 (24 sessions, 204 dollars, no cached price) and its list price doubled on
# 2026-12-01, so its one seat is about 50 dollars a round, against about 6 for a seat of
# hydrogen and 10 for one of neon at effort high. It reviews nothing.
# Reviewers: 3 Sonnet 5.5 from Google at effort medium, 4 hydrogen (xhigh, high and 2 medium)
# and 4 neon (xhigh, high and 2 medium).
AGENTS = {
    "neon": {"backend": "agy", "model": "gemini-4-neon", "effort": "high", "timeout": 1800},
    "neon_xhigh": {"backend": "agy", "model": "gemini-4-neon", "effort": "xhigh",
                   "timeout": 1800},
    "neon_medium": {"backend": "agy", "model": "gemini-4-neon", "effort": "medium",
                    "timeout": 1800},
    "hydrogen": {"backend": "agy", "model": "gemini-4-hydrogen", "effort": "high",
                 "timeout": 1800},
    "hydrogen_xhigh": {"backend": "agy", "model": "gemini-4-hydrogen", "effort": "xhigh",
                       "timeout": 1800},
    "hydrogen_medium": {"backend": "agy", "model": "gemini-4-hydrogen", "effort": "medium",
                        "timeout": 1800},
    "carbon": {"backend": "agy", "model": "gemini-4-carbon", "effort": "high", "timeout": 1800},
    "sonnet": {"backend": "agy", "model": "claude-sonnet-5-5", "effort": "high",
               "timeout": 1800},
    "sonnet_medium": {"backend": "agy", "model": "claude-sonnet-5-5", "effort": "medium",
                      "timeout": 1800},
}
WORK = json.loads((Path(__file__).parent / "work.json").read_text())
WRITERS = ["neon_xhigh", "hydrogen", "hydrogen_xhigh", "neon", "sonnet", "hydrogen_xhigh",
           "carbon", "hydrogen", "sonnet", "neon_xhigh"]
# The loop asks the reviewers in turn, from the place of the number of the attempt on, and
# takes the first of another model than the writer (Loop._partners).
REVIEWERS = ["sonnet_medium", "hydrogen_medium", "neon_medium", "hydrogen_xhigh", "neon_xhigh",
             "sonnet_medium", "hydrogen", "neon_medium", "hydrogen_medium", "neon",
             "sonnet_medium"]
SEATS = sys.argv[5] if len(sys.argv) > 5 else "round1"
CURATE = {"most": 3}
if SEATS in ("round2", "round3"):
    # From round 2 of the first run (2026-12-01), what round 1 showed on the 80 evaluation
    # seeds: neon wrote 58,975 (attempt 10, at xhigh), 32,757 (at xhigh) and 32,569; hydrogen
    # 32,644, 32,532 and, at xhigh, 30,683 and 30,537; Sonnet 31,848 and 30,881; carbon 31,848.
    # Carbon cost 73.10 dollars for its 3 sessions, 40 % of the round, for the seventh program
    # of ten, so its seat goes to neon. Four sessions were stopped at their limit and handed
    # nothing in, three of them at effort xhigh (both revisions of one hydrogen xhigh program):
    # a seat at xhigh gets 36 minutes in place of 30, and hydrogen keeps one writer at xhigh.
    AGENTS["neon_xhigh"]["minutes"] = AGENTS["hydrogen_xhigh"]["minutes"] = 36
    WRITERS = ["neon_xhigh", "hydrogen", "hydrogen_xhigh", "neon", "sonnet", "hydrogen",
               "neon", "hydrogen", "sonnet", "neon_xhigh"]
if SEATS == "round3":
    # Round 3 of the first run, the last that the money allows. Round 2 kept the seats of this
    # block and made 61,901 to 67,221 umol on the evaluation seeds (neon 67,221, 66,928, 66,520
    # and 65,814; hydrogen 66,059, 63,775, 63,661 and 61,901; Sonnet 65,051 and 63,248), but
    # six more sessions of neon and hydrogen were stopped at their limit and handed nothing in,
    # at 30 minutes and at 36, with few plays: the plays were quick (106 s for 16 episodes), so
    # the agents ran out of time on their own work. Every seat of neon and hydrogen gets 40
    # minutes. The search goes to the 4 best programs of the round in place of 2, since the
    # first four stand within 1,200 umol of each other and a search takes about 14 minutes.
    for name in ("neon", "neon_xhigh", "neon_medium", "hydrogen", "hydrogen_xhigh",
                 "hydrogen_medium"):
        AGENTS[name]["minutes"] = 40
    TUNING["best"] = 4
    # The skill agent (Opus, through the Claude tool and the maintainer's plan) was offered all
    # ten programs of round 2 and took 80 minutes and about 13 dollars over them, with 160
    # evaluation episodes for each proposed skill. No round follows round 3 that could use its
    # skills, so there it is offered the 2 best programs only.
    CURATE = {"most": 3, "programs": 2}
assert all(AGENTS[a]["model"] != AGENTS[b]["model"] for a, b in zip(WRITERS[0::2], WRITERS[1::2]))

# The minutes of one session at a desk, the same for every model, as in a1_adm1 and a2_mfc.
MINUTES = 30
# The attempts of a run: 10 are one round.
ATTEMPTS = 40
# The dollars at which the loop asks no agent any more. The maintainer's limit for everything is
# 500 dollars (2026-12-01). Up to 21 sessions can be on their way when the limit is reached, and
# the checks before the run cost some dollars that the run does not count, so the setup stops at
# 460. The loop also starts a round only if the count and the cost of the last round together
# stay within this number.
DOLLARS = float(sys.argv[4]) if len(sys.argv) > 4 else 460


def seat(name, pair):
    entry = {key: value for key, value in AGENTS[name].items() if key != "minutes"}
    return {**entry, "pair": pair,
            "work": {"minutes": AGENTS[name].get("minutes", MINUTES), **WORK[entry["backend"]]}}


REVISE = int(sys.argv[3]) if len(sys.argv) > 3 else 0
# Where the summary of an episode is cut, in decisions (hours): by the day while the panel is
# daily and Bh is alive, then coarser.
PHASES = [0, 24, 48, 96, 144, 192, 240, 288, 336, 384, 432, 480, 600, 720, 960, 1440, 2400]
description = (Path(__file__).parent / "description.txt").read_text().strip()
STEP = 250
first = (math.floor(base / STEP) + 1) * STEP
MARKS = [("hold", base)] + [(f"reach_{mark}", float(mark)) for mark in range(first, 38001, STEP)]
# Round 1 of the first run met every mark of this ladder at once: its selected program made
# 59,290 umol on the evaluation seeds, where the ladder ended at 38,000, far above what any
# controller of the benchmark makes (32,814). A run with no mark left ends ("no subgoal is
# left"). So the ladder goes on from 60,000 every 2,500 umol up to 200,000. Feeding Ri alone at
# the highest flows would bring in pyruvate for about 250,000 umol, so 200,000 is again far away.
MARKS += [(f"reach_{mark}", float(mark)) for mark in range(60000, 200001, 2500)]


def text(name, mark):
    if name == "hold":
        return (f"No evaluation episode failed, and the mean score (butyrate_total, umol) over "
                f"the evaluation episodes is at least {mark:.1f}. This is what the reference "
                f"setting, 1.087, 0.889 and 0.274 mL/h held for the whole episode "
                f"(hold_reference), scored on the evaluation seeds, with no failed episode, so "
                f"the mark asks for a program that does at least as well. The batch check "
                f"check_hold in the checks file tests it.")
    return (f"No evaluation episode failed, and the mean score (butyrate_total, umol) over the "
            f"evaluation episodes is at least {mark:.0f}. The batch check check_{name} in the "
            f"checks file tests it.")


SENSORS = ["ph", "panel_trehalose", "panel_pyruvate", "panel_glucose", "panel_lactate",
           "panel_acetate", "panel_succinate", "panel_formate", "panel_butyrate", "share_bh",
           "share_bt", "share_ri", "panel_age", "share_age", "pyruvate_pump", "glucose_pump",
           "trehalose_pump"]
HIDDEN = ["true_butyrate_made", "true_bh", "true_bt", "true_ri", "true_bh_glucose_mode",
          "true_bh_inactive", "true_bt_mannose_mode", "true_ri_lactate_mode", "true_ri_inactive",
          "true_trehalose", "true_pyruvate", "true_glucose", "true_glutamate", "true_lactate",
          "true_acetate", "true_mannose", "true_succinate", "true_formate", "true_butyrate",
          "inoculum_bh", "inoculum_bt", "inoculum_ri", "pyruvate_reservoir", "glucose_reservoir",
          "trehalose_reservoir", "bh_gone_hour", "ri_gone_hour"]

setup = {
    "goal": "Feed a reactor of 15 mL with three species of gut bacteria through three pumps, "
            "the pyruvate pump, the glucose pump and the trehalose pump, so that the community "
            "makes as much butyrate as possible in 2400 hours. The score of an episode is "
            "butyrate_total (umol): the butyrate that the community made over its 2400 "
            "decisions. An episode fails only when it does not run to the end of its 2400 "
            "decisions. A program with no failed episode ranks above every program with one, "
            "whatever their scores. The goal is the highest mean score over the evaluation "
            "episodes with no failed episode.",
    "description": description,
    "environment": "a3_syntgut:ThreePump",
    "kwargs": {"backend": "jax"},
    "reuse": True,
    "pin": True,
    "halt": {"failures": 3, "seconds": 60},
    "observables": SENSORS + ["butyrate_total", "failed"],
    "hidden": HIDDEN,
    "step_deadline": None,
    "timeout": 900,
    "baseline": {
        "conditions": {name: f"programs/{name}"
                       for name in ("hold_no_trehalose", "hold_three_species",
                                    "hold_complete_wc", "hold_reference")},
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
    "curate": CURATE,
    "pass_rate": 1.0,
    "score": "butyrate_total",
    "failure": "failed",
    "rules": [
        {"name": "no_clock",
         "text": "The program keeps no clock of its own. It does not count its calls of act, the "
                 "decisions, the hours, the days or the results of the panel or of the "
                 "composition that have arrived, and it does not add up time or ages, in its "
                 "memory or anywhere else. Nothing that it does may depend on a value that only "
                 "tells how far the episode has run, because the task gives a controller no "
                 "clock: with the length of an episode, a count would tell how many decisions "
                 "are left. What it reads in one observation is allowed, also where it tells "
                 "something about the time: panel_age and share_age as they are, that share_age "
                 "is None, and that a panel_age above 23 occurs only after hour 336, which the "
                 "task says every controller can tell. What a program keeps from one decision "
                 "to the next is about the reactor, for example earlier readings, averages and "
                 "trends of them, an estimate of a population or of a reservoir that it works "
                 "out from its own readings, or the sum of its control errors, or about what it "
                 "has done, for example the flows it asked for or a flag that a phase of its "
                 "own has ended. A list of the last readings with a fixed largest length is "
                 "allowed. A list or a number that grows with every decision or with every "
                 "sample whatever the reactor does is a count and breaks the rule."},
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
                 "nothing of the plugin (a3_syntgut, bridge) and nothing of soft_control_loop "
                 "except what a skill of the library needs, and it simulates no model of the "
                 "reactor with a solver."},
    ],
    "budgets": {"dollars": DOLLARS, "attempts": ATTEMPTS, "episodes": 80, "max_steps": None},
    "explore": 5,
    "patience": 3,
    "prices": {
        "opus": {"input": 4.0, "output": 20.0, "cached": 0.20},
        "claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "cached": 0.10},
        "gemini-4-neon": {"input": 3.0, "output": 15.0, "cached": 0.15},
        "gemini-4-hydrogen": {"input": 1.5, "output": 7.5, "cached": 0.075},
        "gemini-4-carbon": {"input": 4.0, "output": 20.0},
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
