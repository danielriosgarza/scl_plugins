"""Write setup.json and the marks of checks.py of the a4_moncks plugin.

Usage, from the root of scl_plugins:
    python3 a4_moncks/build/build_setup.py a4_moncks BASE [REVISE [DOLLARS [SEATS [ATTEMPTS]]]]
SEATS is "round1" (the default), "round2" or "round3", the seats of that round of the first run.
BASE is the mean score of programs/pulses_10h5 on the evaluation seeds. The script follows the
builder of a3_syntgut, with the agents that the first run of a3_syntgut ended with, as the
maintainer asked for the first run of a4_moncks on 2026-12-02.
"""
import json, math, re, sys
from pathlib import Path

folder, base = Path(sys.argv[1]), float(sys.argv[2])
# The search of constants. An episode here costs a sixth of one of a3_syntgut (16 lanes of 1008
# decisions in about 18 s on one processor, there 16 lanes of 2400 decisions in about 110 s), so
# the search is the larger one of a1_adm1 again: 6 generations of 24 candidates on 48 seeds, 12
# seeds to rank a generation and the last generation on all seeds, for the 4 best programs of a
# round. It plays at most 2592 episodes for a program.
TUNING = {"seeds": list(range(31001, 31049)), "candidates": 24, "generations": 6,
          "generation_seeds": 12, "full_generations": 1, "constants": 10, "lanes": 16, "best": 4}
EXPERIMENTS = {"seeds": list(range(32001, 32033)), "episodes": 96, "each": 16, "lanes": 16,
               "revision": 48}

# The agents of a round. The maintainer asked on 2026-12-02 for what he asked for a3_syntgut:
# Opus 5.5 with effort high coordinates; the coding agents are several Gemini models in turn and
# Sonnet, Opus and Haiku, sparingly with Claude (his weekly plan); no Fable model; no OpenAI
# model (out of quota). For a3_syntgut he then said in four messages what that means, and the
# first run of a3_syntgut ended with it: every coding agent runs through Google's tool (agy),
# which offers gemini-4-neon, gemini-4-hydrogen and gemini-4-carbon at several efforts and Claude
# Sonnet 5.5 and Opus 5.5 ("why are you not using sonnet?", "no. from Google"); neon and
# hydrogen also at effort xhigh; none runs through the Claude tool and his plan. Google's tool
# offers no Haiku. Opus 5.5 with effort high coordinates and curates the skills through the
# Claude tool, as in a1_adm1, a2_mfc and a3_syntgut.
# 10 write and 11 review.
# Writers: 3 gemini-4-neon (1 at effort xhigh) and 3 gemini-4-hydrogen (1 at xhigh), the two
# models that wrote every selected program of a1_adm1 (run 3), a2_mfc and a3_syntgut; 2 Sonnet
# 5.5 from Google at effort high, whose sessions cost about 1.1 dollars each in a3_syntgut
# against 4 for neon and 2 for hydrogen and end in 5 to 10 minutes; 1 Opus 5.5 from Google at
# effort high, which has not written in a run yet; and 1 gemini-4-carbon. I had left carbon
# out, because its one seat cost 73 dollars in round 1 of a3_syntgut, 40 % of the round, for
# the seventh program of ten. The maintainer asked "why no carbon?" on 2026-12-02 at 05:45 and
# then wrote "yes add one carbon. We can increase the limit cost to 600" (05:47). It takes the
# seat of the third Sonnet writer and reviews nothing. It is counted at 4.00 and 20.00 dollars
# per million tokens with no cached price, an upper bound, as in a3_syntgut.
# Reviewers: 5 Sonnet 5.5 from Google at effort medium, 4 hydrogen (high and 3 medium) and
# 2 neon at medium.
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
    "sonnet": {"backend": "agy", "model": "claude-sonnet-5-5", "effort": "high",
               "timeout": 1800},
    "sonnet_medium": {"backend": "agy", "model": "claude-sonnet-5-5", "effort": "medium",
                      "timeout": 1800},
    "opus": {"backend": "agy", "model": "claude-opus-5-5", "effort": "high", "timeout": 1800},
    "carbon": {"backend": "agy", "model": "gemini-4-carbon", "effort": "high", "timeout": 1800},
}
WORK = json.loads((Path(__file__).parent / "work.json").read_text())
# Neighbours in this list are of two models. (The loop does not always give the two writers of
# a strategy the seats 2k and 2k + 1: in a2_mfc two strategies of a round got two neon writers.)
WRITERS = ["neon_xhigh", "hydrogen", "sonnet", "neon", "hydrogen_xhigh", "sonnet",
           "opus", "hydrogen", "neon", "carbon"]
# The loop asks the reviewers in turn, from the place of the number of the attempt on, and
# takes the first of another model than the writer (Loop._partners).
REVIEWERS = ["sonnet_medium", "hydrogen_medium", "neon_medium", "sonnet_medium", "hydrogen",
             "sonnet_medium", "hydrogen_medium", "neon_medium", "sonnet_medium",
             "hydrogen_medium", "sonnet_medium"]
SEATS = sys.argv[5] if len(sys.argv) > 5 else "round1"
# The skill agent (Opus, through the Claude tool and the maintainer's plan) is offered the 4
# best programs of a round and admits at most 3 skills. Offered all ten programs it took 80
# minutes and about 13 dollars in round 2 of a3_syntgut.
CURATE = {"most": 3, "programs": 4}
FINALISTS = 4
DESK_NOTE = ""
if SEATS in ("round2", "round3"):
    # From round 2 of the first run (2026-12-02). Round 1 gave four programs with no failed
    # episode on the 80 evaluation seeds: neon 0.2576 and 0.2547, carbon 0.2552, Opus from
    # Google 0.2460; Sonnet from Google 0.1613 with none failed and two with 5 and 7 failed;
    # hydrogen 1, 5 and 27 failed. The maintainer then wrote (09:04): "In next round please use
    # claude's Opus, Sonnet and Haiku. You can also wait for more than 30 min for a program and
    # your agentic job is to figure out why a program fails and fix it". So the seats of
    # Google's Opus and Sonnet go to the Claude tool's Opus, Sonnet and Haiku (his plan), and
    # Haiku takes the writer seat of the third hydrogen, the model with the weakest programs
    # of round 1.
    # Why sessions failed in round 1, read from what the stopped tools had printed
    # (runs/run_1/attempts/*/stopped): six sessions were stopped at 31 minutes, and four of
    # them handed nothing in. All four (hydrogen three times, neon once) were working on a
    # simulator of the reactor that they had written themselves from the equations, in a
    # scratch folder, sweeping variants on it for minutes at a time; one had played no real
    # episode in 31 minutes. A desk tells the minutes that are left only in the result of a
    # play, so these sessions never saw the time, and their best variant stood in a scratch
    # file when the tool was stopped. They wrote the simulator because a desk had 96 episodes
    # (and 48 more for each revision), which is 6 plays of 16. One Sonnet session waited 25
    # minutes in a loop "while pgrep -f play.py" that matches its own command line.
    # What is changed: a desk gets 320 episodes and 160 more for each revision (a play of 16
    # episodes takes about 20 s here, so the real episodes are cheaper than a simulator of
    # one's own); neon and hydrogen get 45 minutes; and the description gets the paragraph
    # AT YOUR DESK below. Carbon keeps 30 minutes: its one stopped session handed its program
    # in, and each of its sessions costs about 22 dollars at 30 minutes.
    AGENTS.update({
        "c_sonnet": {"backend": "claude", "model": "sonnet", "effort": "high", "timeout": 1800},
        "c_sonnet_medium": {"backend": "claude", "model": "sonnet", "effort": "medium",
                            "timeout": 1800},
        "c_opus": {"backend": "claude", "model": "opus", "effort": "high", "timeout": 1800},
        "c_haiku": {"backend": "claude", "model": "haiku", "effort": "high", "timeout": 1800},
        "c_haiku_medium": {"backend": "claude", "model": "haiku", "effort": "medium",
                           "timeout": 1800},
    })
    for name in ("neon", "neon_xhigh", "neon_medium", "hydrogen", "hydrogen_xhigh",
                 "hydrogen_medium"):
        AGENTS[name]["minutes"] = 45
    WRITERS = ["neon_xhigh", "hydrogen", "c_sonnet", "neon", "hydrogen_xhigh", "c_opus",
               "c_haiku", "neon", "c_sonnet", "carbon"]
    REVIEWERS = ["c_sonnet_medium", "hydrogen_medium", "c_haiku_medium", "neon_medium",
                 "c_sonnet_medium", "c_haiku_medium", "hydrogen_medium", "c_sonnet_medium",
                 "neon_medium", "c_haiku_medium", "hydrogen_medium"]
    EXPERIMENTS = {"seeds": list(range(32001, 32257)), "episodes": 320, "each": 16, "lanes": 16,
                   "revision": 160}
    # What the selection of round 1 showed (09:57): the four finalists, none with a failed
    # episode among the 80 evaluation episodes, lost a species in 2 to 4 of the 100 selection
    # episodes (attempt 10, carbon: 2; attempts 9 and 7: 3; attempt 4: 4). Every loss came in
    # the last 13 hours of the week, with the yeast 0.000 to 0.020 gDW/L below its threshold,
    # in an episode whose yeast dies 1.09 to 1.19 times faster than nominal; on the evaluation
    # episodes the same programs ended their worst episode 0.002 to 0.008 above the threshold.
    # So a program with no failed episode on the episodes it was made on is not yet one that
    # keeps both species on new ones, and the test seeds are new ones. Three changes follow.
    # The agents are told what happened, as counts and margins and without a seed (the
    # paragraph ON EPISODES THAT NOBODY HAS PLAYED below). A desk draws its episodes from 256
    # experiment seeds in place of 32, so that 320 episodes are 256 different ones. And the
    # search of constants ranks on 96 seeds in place of 48 (16 for a generation), for the 3
    # best programs of a round: a setting with 3 % of its episodes lost passes 48 seeds with no
    # loss about one time in four, and 96 seeds one time in twenty. The selection replays 6
    # finalists in place of 4.
    TUNING = {"seeds": list(range(31001, 31097)), "candidates": 24, "generations": 6,
              "generation_seeds": 16, "full_generations": 1, "constants": 10, "lanes": 16,
              "best": 3}
    FINALISTS = 6
    DESK_NOTE = (
        "\n\nON EPISODES THAT NOBODY HAS PLAYED. A run selects its program on 100 selection "
        "episodes that no agent plays, by the fewest failed episodes first and then by the "
        "mean score. In the first round of this run the four best programs had no failed "
        "episode among the 80 evaluation episodes, and each of them lost a species in 2 to 4 "
        "of the 100 selection episodes. Every one of these losses was the yeast, in the last "
        "13 hours of the week, by 0.000 to 0.020 gDW/L below its threshold of 0.25, in an "
        "episode whose yeast dies 1.09 to 1.19 times faster than nominal. On the evaluation "
        "episodes the same programs had ended their worst episode with the yeast only 0.002 "
        "to 0.008 gDW/L above the threshold. So these programs harvested down to the "
        "threshold on the episodes that they were made on, and a new episode fell below it. "
        "A program does not know its yeast to 0.01 gDW/L: the yeast share is read with an "
        "error of 0.013 and OD600 with an error of 5 %. Judge a program by the lowest_yeast "
        "and the lowest_ecoli of every episode that you play, not only by the count of failed "
        "episodes: the smallest margin over all your episodes says how safe the program is on "
        "an episode that you have not played, and a program whose worst episode ends within "
        "0.01 gDW/L of a threshold will lose a species on some new episode. Your desk draws "
        "its episodes from 256 different ones (--first 0 to 255), so play your final program "
        "on many of them, the ones with a fast-dying yeast above all. A harvest that is 1 % "
        "lower with no species lost on any episode beats a harvest that is 1 % higher with "
        "one episode in fifty lost.")
    DESK_NOTE += (
        "\n\nAT YOUR DESK. This paragraph is for a coding agent that works at a desk with "
        "play.py. A play of 16 episodes takes about 20 to 40 seconds, and your budget of "
        "episodes is large, so try your variants on the real episodes with play.py. Do not "
        "spend your session on a simulator of the reactor that you write yourself: in an "
        "earlier round four sessions did, were stopped at their time limit with their best "
        "variant in a scratch file, and handed nothing in. You have no clock of your own. "
        "Every result of play.py ends with the minutes that are left, and python3 play.py "
        "--left prints them at once without a play: look at them every few minutes, and "
        "after every command that ran for more than a minute. Keep program.py current at all "
        "times: as soon as a variant beats what stands in program.py on equal episodes, copy "
        "it to program.py, because a session that is stopped hands in what stands in "
        "program.py at that moment and nothing else. Work in this folder and not in a "
        "scratch folder elsewhere. play.py returns when its episodes are played: run it in "
        "the foreground and read its output, and do not wait for it in a loop over pgrep or "
        "ps, which finds its own command line and never ends.")
if SEATS == "round3":
    # Round 3 of the first run, the last that the money allows (2026-12-02, 15:55). Round 2
    # kept the seats of the block above: no session failed, all ten programs had no failed
    # episode on the 80 evaluation seeds (0.2439 to 0.2583), and of the six finalists five
    # lost one of the 100 selection episodes and one lost two (round 1: 2 to 4 each). All six
    # lost the same episode, whose yeast dies 1.19 times faster than nominal, the top of the
    # range, after a short batch: at hour 163 to 167.5, at 0.239 to 0.248 gDW/L, having fed
    # 7.0 to 7.4 L. I played fixed schedules on that episode by hand: pulses of 3 h at 0.2 L/h
    # every 14 h (7.2 L) keep the yeast at 0.255 and score 0.192, and 0.03 L/h keeps it at
    # 0.271, so the episode can be kept. The agents are told this corner, again with no seed
    # named. The seats stay. The selection replays 8 finalists. No round follows that could
    # use the skills of round 3, so the skill agent is offered the 2 best programs only.
    FINALISTS = 8
    CURATE = {"most": 3, "programs": 2}
    DESK_NOTE = DESK_NOTE.replace("\n\nAT YOUR DESK.", (
        " In the second round the agents were told this. No program of that round had a "
        "failed evaluation episode, and of its six best programs five lost one of the 100 "
        "selection episodes and one lost two. All six lost the same episode: its yeast dies "
        "1.19 times faster than nominal, the top of the range of 0.8 to 1.2, its E. coli dies "
        "0.87 times as fast as nominal, and its batch was short (12.3 h, so it starts with "
        "glucose left). In that episode the yeast falls all week, from about 1.0 gDW/L after "
        "the first day, and the six programs fed 7.0 to 7.4 L and fell below the threshold "
        "between hour 163 and hour 167.5, at 0.239 to 0.248 gDW/L at their lowest: they were "
        "0.3 L of feed, or a few hours of pause, from keeping it. The episode can be kept: a "
        "fixed schedule of 3 h at 0.2 L/h every 14 h, 7.2 L in all, keeps its yeast at 0.255 "
        "gDW/L and scores 0.192, and a constant 0.03 L/h keeps it at 0.271. So what is left "
        "to solve is the corner of the draws: the fastest-dying yeast, together with a "
        "slow-dying E. coli. A program has to tell that corner from its readings within the "
        "first days, by how fast its yeast share falls in a pulse and how little it gains in "
        "a pause, and then feed that culture less in all and end its week with more margin "
        "than the others, without giving up harvest on the cultures whose yeast holds. On "
        "your desk the tables give death_yeast for every episode: of the 256 experiment "
        "episodes about one in eight has a death_yeast above 0.0160 per hour (1.155 times "
        "nominal). Play those episodes on purpose, and hand in a program whose lowest_yeast "
        "is at least 0.265 gDW/L in every one of them."
        "\n\nAT YOUR DESK."))
    assert "top of the range" in DESK_NOTE
assert all(AGENTS[a]["model"] != AGENTS[b]["model"] for a, b in zip(WRITERS[0::2], WRITERS[1::2]))

# The minutes of one session at a desk, the same for every model, as in a1_adm1, a2_mfc and
# a3_syntgut. Longer sessions (36 and 40 minutes) did not end the sessions that are stopped at
# their limit in a3_syntgut, and cost more.
MINUTES = 30
# The attempts of a run: 10 are one round.
ATTEMPTS = int(sys.argv[6]) if len(sys.argv) > 6 else 40
# The dollars at which the loop asks no agent any more. The maintainer's limit for everything was
# 500 dollars and is 600 since he added the carbon seat (2026-12-02, 05:47). Up to 21 sessions
# can be on their way when the limit is reached, and the checks before the run cost some dollars
# that the run does not count, so the setup stops at 560. The loop also starts a round only if the count and the cost of the last round together
# stay within this number, and it drops a round whose count reaches the number before its
# reviews are done, so a round is only begun by hand (tools/boundary.sh) when the count, the
# cost of the dearest round so far and a sixth of it more stay within 560.
DOLLARS = float(sys.argv[4]) if len(sys.argv) > 4 else 560


def seat(name, pair):
    entry = {key: value for key, value in AGENTS[name].items() if key != "minutes"}
    return {**entry, "pair": pair,
            "work": {"minutes": AGENTS[name].get("minutes", MINUTES), **WORK[entry["backend"]]}}


REVISE = int(sys.argv[3]) if len(sys.argv) > 3 else 0
# Where the summary of an episode is cut, in decisions (10 minutes each): the first hour, the
# first 4 and 12 hours, the first day, and then by the day.
PHASES = [0, 6, 24, 72, 144, 288, 432, 576, 720, 864, 1008]
description = (Path(__file__).parent / "description.txt").read_text().strip() + DESK_NOTE
# The marks: BASE, then every 0.0025 gDW/h up to 0.30 and every 0.005 gDW/h up to 0.60. The
# ladder ends above what the feed can give: 9.6 L hold 288 g of glucose, and the pathway that
# makes the most biomass of a gram of glucose, the yeast's fermentation with its acetate and
# ethanol used again, makes 0.1816 + 0.0745 * 0.2852 + 0.3869 * 0.2865 = 0.314 gDW, so 90 gDW
# or 0.54 gDW/h. The ladder of the first run of a3_syntgut ended at what looked far away, was
# passed in one round, and a run with no mark left ends.
STEP = 0.0025
first = math.floor(base / STEP) + 1
MARKS = [("hold", base)] + [(f"reach_{round(n * STEP * 10000):04d}", round(n * STEP, 4))
                            for n in range(first, round(0.30 / STEP) + 1)]
MARKS += [(f"reach_{round(n * 0.005 * 10000):04d}", round(n * 0.005, 4)) for n in range(61, 121)]


def text(name, mark):
    if name == "hold":
        return (f"No evaluation episode failed, and the mean score (coexist_harvest, gDW/h) "
                f"over the evaluation episodes is at least {mark:.4f}. This is what the "
                f"reference pulses of the task, 0.2 L/h for 3 h after a pause of 7.5 h in every "
                f"period of 10.5 h (pulses_10h5), scored on the evaluation seeds, where they "
                f"lost a species in 25 of the 80 episodes, which score 0. The mark asks for a "
                f"program that scores at least as much and loses no species. The batch check "
                f"check_hold in the checks file tests it.")
    return (f"No evaluation episode failed, and the mean score (coexist_harvest, gDW/h) over "
            f"the evaluation episodes is at least {mark:.4f}. The batch check check_{name} in "
            f"the checks file tests it.")


SENSORS = ["yeast_share", "od600", "glucose_sample", "acetate_sample", "ethanol_sample", "clock",
           "feed_left", "share_age", "sample_age", "feed_pump"]
RECORD = ["coexist_harvest", "harvest", "harvest_ecoli", "harvest_yeast", "lowest_ecoli",
          "lowest_yeast", "hours_to_first_loss", "lost_a_species", "feed_used", "failed"]
HIDDEN = ["true_harvest", "true_ecoli", "true_yeast", "true_glucose", "true_acetate",
          "true_ethanol", "true_e_b1", "true_e_b2", "true_e_b3", "true_e_y1", "true_e_y2",
          "true_e_y3", "true_e_y4", "batch_hours", "death_ecoli", "death_yeast"]

setup = {
    "goal": "Run the feed pump of a reactor of 1 L in which E. coli and yeast grow together, for "
            "168 hours, so that as much biomass as possible leaves with the effluent while both "
            "species stay in the reactor. The score of an episode is coexist_harvest (gDW/h): "
            "the biomass harvested per hour if E. coli stayed at or above 0.40 gDW/L and the "
            "yeast at or above 0.25 gDW/L at every reading, and 0 otherwise. An episode fails "
            "when a species falls below its threshold or when it does not run to the end of its "
            "1008 decisions. A program with no failed episode ranks above every program with "
            "one, whatever their scores. The goal is the highest mean score over the evaluation "
            "episodes with no failed episode.",
    "description": description,
    "environment": "a4_moncks:Coexist",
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
                       for name in ("hold_003", "hold_005", "pulses_14h", "pulses_10h5")},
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
    "score": "coexist_harvest",
    "failure": "failed",
    "rules": [
        {"name": "own_memory",
         "text": "The program keeps everything that it remembers in the memory dict that act "
                 "receives. It keeps nothing in a variable of a module that it changes, in a "
                 "default argument, in an attribute of a function, in a file or anywhere else "
                 "outside that dict, so that no episode can learn from another one. Constants of "
                 "a module that are never changed are allowed."},
        {"name": "observation_only",
         "text": "The observation that act receives is the program's only source about the "
                 "episode. The program reads no file, no environment variable and no clock of the "
                 "computer (the sensor clock of the observation is the time of the episode and "
                 "is allowed), and it draws no random number, so the same readings always give "
                 "the same actions. It imports nothing of microbesGYM (mgym_engine, mgym_bench), "
                 "nothing of the plugin (a4_moncks, bridge) and nothing of soft_control_loop "
                 "except what a skill of the library needs, and it simulates no model of the "
                 "reactor with a solver."},
    ],
    "budgets": {"dollars": DOLLARS, "attempts": ATTEMPTS, "episodes": 80, "max_steps": None},
    "explore": 5,
    "patience": 3,
    "prices": {
        "opus": {"input": 4.0, "output": 20.0, "cached": 0.20},
        "sonnet": {"input": 2.0, "output": 10.0, "cached": 0.10},
        "haiku": {"input": 0.10, "output": 0.50, "cached": 0.01},
        "claude-opus-5-5": {"input": 4.0, "output": 20.0, "cached": 0.20},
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
