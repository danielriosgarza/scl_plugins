"""Run the Gemini tool (agy) with the given arguments inside the sandbox of a desk, so that it
never signs in through the keyring of the desktop (which deletes the sandbox's token file).
Run from scl_plugins/a5_photohydrogen: uv run python tools/agy_confined.py --help"""
import json, subprocess, sys, tempfile
from pathlib import Path
from soft_control_loop.agents import confined

work = json.loads(Path("build/work.json").read_text())["agy"]
with tempfile.TemporaryDirectory() as desk, tempfile.TemporaryDirectory() as cover:
    line = confined([str(Path("~/.local/bin/agy").expanduser()), *sys.argv[1:]], desk,
                    read=work["read"], write=work["write"], only=work["only"], cover=cover)
    done = subprocess.run(line, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    print(done.stdout[-6000:]); print(done.stderr[-3000:], file=sys.stderr)
