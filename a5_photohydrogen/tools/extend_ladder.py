"""Put the fixed milestones of setup.json and the checks file into the checkpoint of a run whose
ladder was extended: the marks that the checkpoint does not know are added to its map as open
milestones, and its protocol takes the new list of names and the new checks file. A resume
refuses a changed ladder otherwise (Loop._protocol), and a run whose marks are all met ends.
Marks that the checkpoint knows are left as they are, so nothing that was met is changed.
Run from scl_plugins/a5_photohydrogen: python3 tools/extend_ladder.py runs/run_1"""
import json, sys
from pathlib import Path

run = Path(sys.argv[1])
setup = json.loads(Path("setup.json").read_text())
path = run / "checkpoint.json"
state = json.loads(path.read_text())
known = [m["name"] for m in state["map"]["milestones"]]
names = [m["name"] for m in setup["milestones"]]
assert names[:len(known)] == known, "the new ladder must start with the old one"
assert state["protocol"]["fixed milestones"] == known
added = setup["milestones"][len(known):]
for milestone in added:
    state["map"]["milestones"].append({"name": milestone["name"],
                                       "description": milestone["description"], "subgoals": [],
                                       "met": False, "met_by": [], "dropped": ""})
state["protocol"]["fixed milestones"] = names
state["protocol"]["checks file"] = Path(setup["checks"]).read_text()
temporary = path.with_suffix(".tmp")
temporary.write_text(json.dumps(state))
temporary.replace(path)
print("added", len(added), "marks from", added[0]["name"], "to", added[-1]["name"])
