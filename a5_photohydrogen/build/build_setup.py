"""Write setup.json and the marks of checks.py of the a5_photohydrogen plugin.

Usage, from the root of scl_plugins:
    python3 a5_photohydrogen/build/build_setup.py a5_photohydrogen BASE [REVISE [DOLLARS [SEATS [ATTEMPTS]]]]
SEATS is "round1" (the default), the seats of that round of the first run.
BASE is the mean score of programs/n2_glucose_010 on the evaluation seeds. The script follows the
builder of a4_moncks, with the agents that the maintainer asked for the first run of
a5_photohydrogen on 2026-12-14.
"""
import json, math, re, sys
from pathlib import Path

folder, base = Path(sys.argv[1]), float(sys.argv[2])
# What an episode costs here, measured on one pinned processor core with the backend jax: a
# fixed setting 5 s, a program with feedback about 19 s alone and about 11 s in a batch of lanes
# (16 lanes of 480 decisions in 170 to 190 s, 4 lanes in 46 s: lanes gain a factor of 1.7 here
# and no more, whatever their number). That is the cost of a3_syntgut (16 lanes in 110 s), so
# the search of constants is between the one of a3_syntgut and the one of a4_moncks: 5
# generations of 20 candidates on 40 seeds, 10 seeds to rank a generation and the last
# generation on all seeds, for the 3 best programs of a round. It plays at most 1600 episodes
# for a program, about 25 minutes on 12 cores.
TUNING = {"seeds": list(range(31001, 31041)), "candidates": 20, "generations": 5,
          "generation_seeds": 10, "full_generations": 1, "constants": 10, "lanes": 16, "best": 3}
# A desk plays at most 16 episodes at a time, 8 side by side in a child, so a play of 16 takes
# two cores and about 100 s. A desk has 240 episodes, 15 such plays, and 96 more for each
# revision, drawn from 256 experiment seeds. In a4_moncks desks with 96 episodes led agents to
# write simulators of their own; the size there became 320 episodes of 3 s.
EXPERIMENTS = {"seeds": list(range(32001, 32257)), "episodes": 240, "each": 16, "lanes": 8,
               "revision": 96}

# The agents of a round. The maintainer asked on 2026-12-14: "In the loop Opus 5.5 high is the
# coordinator. use multiple Gemini models (alternate as needed), use 2 ChatGpt Astra 6.3 xhigh,
# and use Sonnet, Opus, and Haiku. Use up to $500."
# - Opus 5.5 with effort high coordinates and curates the skills, through the Claude tool.
# - Sonnet, Opus and Haiku write and review through the Claude tool, as he asked for a4_moncks
#   from its second round on ("please use claude's Opus, Sonnet and Haiku"); Google's tool
#   offers no Haiku.
# - Two seats of gpt-6.3-astra at effort xhigh write, through the Codex tool. They review
#   nothing: a review is short, and the model costs 8 and 40 dollars per million tokens.
# - Gemini through Google's tool (agy): gemini-4-neon and gemini-4-hydrogen, each with one seat
#   at effort high and one at xhigh, and one seat of gemini-4-carbon at effort high, which the
#   maintainer asked to have in a4_moncks ("why no carbon?"), where it wrote the selected
#   program and cost 207 of 508 dollars. It reviews nothing.
# 10 write and 11 review.
AGENTS = {
    "astra": {"backend": "codex", "model": "gpt-6.3-astra", "effort": "xhigh", "timeout": 1800},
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
    "carbon": {"backend": "agy", "model": "gemini-4-carbon", "effort": "high", "timeout": 1800,
               "minutes": 30},
    "c_sonnet": {"backend": "claude", "model": "sonnet", "effort": "high", "timeout": 1800},
    "c_sonnet_medium": {"backend": "claude", "model": "sonnet", "effort": "medium",
                        "timeout": 1800},
    "c_opus": {"backend": "claude", "model": "opus", "effort": "high", "timeout": 1800},
    "c_haiku": {"backend": "claude", "model": "haiku", "effort": "high", "timeout": 1800},
    "c_haiku_medium": {"backend": "claude", "model": "haiku", "effort": "medium",
                       "timeout": 1800},
}
WORK = json.loads((Path(__file__).parent / "work.json").read_text())
# Neighbours in this list are of two models. (The loop does not always give the two writers of
# a strategy the seats 2k and 2k + 1.)
WRITERS = ["astra", "neon", "c_opus", "hydrogen", "astra", "neon_xhigh", "c_sonnet", "carbon",
           "c_haiku", "hydrogen_xhigh"]
# The loop asks the reviewers in turn, from the place of the number of the attempt on, and
# takes the first of another model than the writer (Loop._partners).
REVIEWERS = ["c_sonnet_medium", "hydrogen_medium", "c_haiku_medium", "neon_medium",
             "c_sonnet_medium", "c_haiku_medium", "hydrogen_medium", "c_sonnet_medium",
             "neon_medium", "c_haiku_medium", "hydrogen_medium"]
SEATS = sys.argv[5] if len(sys.argv) > 5 else "round1"
# From round 2 of the first run on. Round 1 cost 242 dollars at list prices: gemini-4-carbon 102
# (one seat, 31 to 36 dollars a session, 11.92 on the evaluation seeds), gemini-4-neon 59 (the
# seat at xhigh wrote the selected program, 14.65), gpt-6.3-astra 42 (14.56 and 14.44),
# gemini-4-hydrogen 28, Opus 10 with the coordinator's part (14.07), Sonnet 2, Haiku 0.3. I
# began round 2 with cheaper seats and without carbon; the maintainer had written, in messages
# that I read only then: "use high effort. dont worry too much about the budget. you can count
# all gemini models 10% og what you are currently counting", "you can increase the budget. I
# want a second run" and "I dont gemini model out". So that round was stopped after four
# minutes, the writers are those of round 1, with carbon, the reviewers work at effort high in
# place of medium, and the Gemini models count at a tenth of their list prices (GEMINI below).
# "round4": for any round after the first run. The maintainer had written "2 neon extr high" on
# 14 December at 12:20, before the first start, and I read it only after the run: both neon
# writers at xhigh. The first run had one neon writer at high and one at xhigh.
GEMINI = 1.0
if SEATS in ("round2", "round4"):
    GEMINI = 0.1
    REVIEWERS = ["c_sonnet", "hydrogen", "c_haiku", "neon", "c_sonnet", "c_haiku", "hydrogen",
                 "c_sonnet", "neon", "c_haiku", "hydrogen"]
    if SEATS == "round4":
        WRITERS = ["neon_xhigh" if name == "neon" else name for name in WRITERS]
else:
    assert SEATS == "round1"
# The skill agent (Opus, through the Claude tool) is offered the 4 best programs of a round and
# admits at most 3 skills.
CURATE = {"most": 3, "programs": 4}
# The selection replays 6 finalists: in a4_moncks programs with no failed episode among the 80
# evaluation episodes failed 1 to 4 of the 100 selection episodes.
FINALISTS = 6
# For a coding agent at a desk. The paragraph follows what a4_moncks learned in its first round:
# sessions that wrote a simulator of their own were stopped with their best variant outside
# program.py, and an agent sees the minutes that are left only in the result of a play.
DESK_NOTE = (
    "\n\nAT YOUR DESK. This paragraph is for a coding agent that works at a desk with play.py. An "
    "episode here is 80 days of a stiff model: a play of 16 episodes takes about 2 minutes, a "
    "play of 4 about 1 minute. Your budget of episodes is sized for that, so plan your plays: "
    "few variants at a time, on equal episodes (the same --first and --episodes), and read the "
    "tables of the episodes that a play leaves, which hold the true values of every decision, "
    "before you play again. An episode has to be judged over all its 80 days: a culture that is "
    "fed too much scores best for weeks and fails in the run-out. You have no clock of your "
    "own. Every result of play.py ends with the minutes that are left, and python3 play.py "
    "--left prints them at once without a play: look at them every few minutes, and after every "
    "command that ran for more than a minute. Keep program.py current at all times: as soon as "
    "a variant beats what stands in program.py on equal episodes, with no failed episode, copy "
    "it to program.py, because a session that is stopped hands in what stands in program.py at "
    "that moment and nothing else. If you write a model of the reactor of your own to try ideas "
    "faster, keep it small, check it against a played episode before you trust it, and do not "
    "let it take your session: in an earlier task four sessions did, were stopped at their time "
    "limit with their best variant in a scratch file, and handed nothing in. Work in this "
    "folder and not in a scratch folder elsewhere. play.py returns when its episodes are "
    "played: run it in the foreground and read its output, and do not wait for it in a loop "
    "over pgrep or ps, which finds its own command line and never ends."
    "\n\nON EPISODES THAT NOBODY HAS PLAYED. A run selects its program on 100 selection episodes "
    "that no agent plays, by the fewest failed episodes first and then by the mean score. In "
    "an earlier task of this benchmark, programs with no failed episode among the 80 evaluation "
    "episodes failed 1 to 4 of the 100 selection episodes: they had been pushed to the edge on "
    "the episodes that they were made on, and a new episode fell over it. Here the edge is the "
    "acid edge and the fading of the hydrogen, and what moves it from culture to culture is "
    "drawn: light_reaching, gas_transfer and glucose_stock, which the tables give for every "
    "episode. Judge a program by the smallest margins over all the episodes that you play, the "
    "lowest min_ph and end_ph and the smallest lasting_margin, and not only by the count of "
    "failed episodes, and play your final program on the corners of the draws on purpose: the "
    "strongest glucose stock with the weakest light, the slowest gas transfer, and their "
    "opposites. A score that is 2 % lower with no culture lost on any episode beats a score "
    "that is 2 % higher with one episode in fifty lost.")
assert all(AGENTS[a]["model"] != AGENTS[b]["model"] for a, b in zip(WRITERS[0::2], WRITERS[1::2]))

# The minutes of one session at a desk. An episode costs 4 to 6 times what one of a4_moncks
# costs, where 45 minutes ended the failed sessions of the Gemini models, so a session has 45
# minutes here; carbon has 30, as there (about 22 dollars a session at 30 minutes).
MINUTES = 45
# The attempts of a run: 10 are one round.
ATTEMPTS = int(sys.argv[6]) if len(sys.argv) > 6 else 30
# The dollars at which the loop asks no agent any more. The maintainer's limit for everything is
# 500 dollars. Up to 21 sessions can be on their way when the limit is reached, a session of
# carbon or of gpt-6.3-astra can cost 20 dollars, and the checks before the run cost some
# dollars that the run does not count, so the setup stops at 450. The loop also starts a round
# only if the count and the cost of the last round together stay within this number, and it
# drops a round whose count reaches the number before its reviews are done, so a round is only
# begun by hand (tools/boundary.sh) when the count, the cost of the dearest round so far and a
# sixth of it more stay within the number.
# The first run ended by itself after round 1 at 243.20 dollars, because that count and the
# 241.77 dollars of round 1 pass 450. Round 2 was begun with this number at 490: the loop
# begins a round only if the count and the cost of the last round stay within it, and two
# starts that were given up had brought the count to 245.09. The run's count then holds
# round 1 at list prices and the later rounds with Gemini at a tenth; by the maintainer's way
# of counting, round 1 cost 73.38 dollars and 490 here is 320.
DOLLARS = float(sys.argv[4]) if len(sys.argv) > 4 else 450


def seat(name, pair):
    entry = {key: value for key, value in AGENTS[name].items() if key != "minutes"}
    return {**entry, "pair": pair,
            "work": {"minutes": AGENTS[name].get("minutes", MINUTES), **WORK[entry["backend"]]}}


REVISE = int(sys.argv[3]) if len(sys.argv) > 3 else 0
# Where the summary of an episode is cut, in decisions (4 hours each): the first day, the days
# 2 to 3, 4 to 7, 8 to 10, 11 to 20, 21 to 35, 36 to 50 and 51 to 60, and the run-out in two
# halves.
PHASES = [0, 6, 18, 42, 60, 120, 210, 300, 360, 420, 480]
description = (Path(__file__).parent / "description.txt").read_text().strip() + DESK_NOTE
# The marks: BASE, then every 0.25 mL/L/d up to 20, every 1 up to 40 and every 5 up to 100. No
# bound of the model ends the ladder closely: the carbon of the medium at the rate at which the
# medium pump does not yet wash the alga out would give several hundred mL/L/d. The best fixed
# setting of the plugin's map scores 4.6, and the task's description names 10.25 as the best
# fixed setting of each culture with its drawn values known, so a ladder to 100 leaves a factor
# of ten. The ladder of the first run of a3_syntgut ended at what looked far away, was passed
# in one round, and a run with no mark left ends; tools/extend_ladder.py adds marks to a run.
STEP = 0.25
first = math.floor(base / STEP) + 1
MARKS = [("hold", base)] + [(f"reach_{round(n * STEP * 100):05d}", round(n * STEP, 2))
                            for n in range(first, round(20 / STEP) + 1)]
MARKS += [(f"reach_{n * 100:05d}", float(n)) for n in range(21, 41)]
MARKS += [(f"reach_{n * 100:05d}", float(n)) for n in range(45, 101, 5)]


def text(name, mark):
    if name == "hold":
        return (f"No evaluation episode failed, and the mean score (hydrogen, mL/L/d) over the "
                f"evaluation episodes is at least {mark:.4f}. This is what the best fixed setting "
                f"of the map of this setup, the lamp at 100, no fresh medium, the glucose pump "
                f"at 0.1 mL/d and nitrogen as the fresh gas (n2_glucose_010), scored on the "
                f"evaluation seeds, where it lost no culture. The batch check check_hold in the "
                f"checks file tests it.")
    return (f"No evaluation episode failed, and the mean score (hydrogen, mL/L/d) over the "
            f"evaluation episodes is at least {mark:.2f}. The batch check check_{name} in the "
            f"checks file tests it.")


SENSORS = ["ph", "headspace_hydrogen", "headspace_oxygen", "chlorophyll", "acetate_sample",
           "glucose_sample", "hours_since_harvest", "sample_age", "lamp", "medium_pump",
           "glucose_pump", "fresh_gas_oxygen"]
RECORD = ["hydrogen", "hydrogen_start", "hydrogen_middle", "hydrogen_end", "hydrogen_run_out",
          "hydrogen_last_days", "lasting_margin", "acid_time_run_out", "collapsed", "end_ph",
          "min_ph", "failed"]
HIDDEN = ["true_ph", "true_hydrogen", "true_gas_oxygen", "true_oxygen", "true_chlorophyll",
          "true_bacterium", "true_reserve", "true_acetate", "true_glucose", "true_formate",
          "true_ethanol", "true_lactate", "true_ammonium", "true_inorganic_carbon",
          "light_reaching", "gas_transfer", "medium_acetate", "glucose_stock"]

setup = {
    "goal": "Run a fed reactor of 100 mL with a culture of the alga Chlamydomonas reinhardtii "
            "and the bacterium Escherichia coli for 80 days, by setting a lamp, a medium pump, "
            "a glucose pump and the oxygen of the fresh gas every 4 hours, so that as much "
            "hydrogen as possible is collected at the daily harvests of the first 60 days and "
            "the reactor still works in the 20 days after them. The score of an episode is "
            "hydrogen (mL of hydrogen per litre of culture per day, the mean of the 60 scored "
            "harvests). An episode fails when the reactor does not last: the true pH is below "
            "6.0 at the end of a decision of the last 20 days, or the last five harvests hold "
            "less than half of the score in the mean, or the episode does not run to the end "
            "of its 480 decisions. A program with no failed episode ranks above every program "
            "with one, whatever their scores. The goal is the highest mean score over the "
            "evaluation episodes with no failed episode.",
    "description": description,
    "environment": "a5_photohydrogen:FedReactor",
    "kwargs": {"backend": "jax"},
    "reuse": True,
    "pin": True,
    "halt": {"failures": 3, "seconds": 60},
    "observables": SENSORS + RECORD,
    "hidden": HIDDEN,
    "step_deadline": None,
    "timeout": 900,
    "baseline": {
        "conditions": {name: f"programs/{name}"
                       for name in ("n2_glucose_005", "dim_n2_glucose_005",
                                    "air_medium_glucose_020", "n2_glucose_010")},
        "seeds": list(range(6001, 6021)),
    },
    "seeds": {"debug": [6001, 6002], "evaluation": list(range(6021, 6101))},
    "selection": {"seeds": list(range(30001, 30101)), "finalists": FINALISTS, "timeout": 900},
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
    "score": "hydrogen",
    "failure": "failed",
    "rules": [
        {"name": "no_clock",
         "text": "The program keeps no clock of its own. It does not count its calls of act, the "
                 "decisions, the days, the harvests or the samples that have arrived, and it "
                 "does not add up time, in its memory or anywhere else. Nothing that it does may "
                 "depend on a value that only tells how far the episode has run, because the "
                 "task gives a controller no time but the time since the last harvest: with the "
                 "length of an episode, a count would tell how many scored days are left. The "
                 "sensor hours_since_harvest is allowed, and so is everything that follows from "
                 "it alone, such as the part of the day. What a program keeps from one decision "
                 "to the next is about the culture, for example earlier readings, averages and "
                 "trends of them or the sum of its control errors, or about what it has done, "
                 "for example the settings it asked for or a flag that a phase of its own has "
                 "ended, which it sets from its readings and not from a count. A list of the "
                 "last readings with a fixed largest length is allowed, for example the "
                 "readings of the last days. A list or a number that grows with every decision "
                 "or every day whatever the culture does is a count and breaks the rule."},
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
                 "nothing of the plugin (a5_photohydrogen, bridge) and nothing of "
                 "soft_control_loop except what a skill of the library needs, and it simulates "
                 "no model of the reactor with a solver."},
    ],
    "budgets": {"dollars": DOLLARS, "attempts": ATTEMPTS, "episodes": 80, "max_steps": None},
    "explore": 5,
    "patience": 3,
    "prices": {
        "opus": {"input": 4.0, "output": 20.0, "cached": 0.20},
        "sonnet": {"input": 2.0, "output": 10.0, "cached": 0.10},
        "haiku": {"input": 0.10, "output": 0.50, "cached": 0.01},
        "gpt-6.3-astra": {"input": 8.0, "output": 40.0, "cached": 0.40},
        "gemini-4-neon": {"input": 3.0 * GEMINI, "output": 15.0 * GEMINI,
                          "cached": 0.15 * GEMINI},
        "gemini-4-hydrogen": {"input": 1.5 * GEMINI, "output": 7.5 * GEMINI,
                              "cached": 0.075 * GEMINI},
        "gemini-4-carbon": {"input": 4.0 * GEMINI, "output": 20.0 * GEMINI},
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
