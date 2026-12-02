"""The desk trial of scl agents for the first coder entry of the setup with the given model.
Run from scl_plugins/a3_syntgut: uv run python tools/try_desk.py MODEL [EFFORT]"""
import json, sys
from soft_control_loop import config

if __name__ == "__main__":
    setup = json.load(open("setup.json"))
    entry = next(c for c in setup["roles"]["coders"] if c["model"] == sys.argv[1]
                 and (len(sys.argv) < 3 or c.get("effort") == sys.argv[2]))
    print({k: v for k, v in entry.items() if k != "work"})
    print(json.dumps(config._try_desk("coder", entry, setup["prices"])))
