"""Run frame.py's LAYOUT only, with no solid modelling, to get the skeleton.

frame.py spends its 25 minutes fusing 219 tubes and exporting STEP. The member
list that study S4 actually solves is decided before any of that. This execs
frame.py's source up to the fuse, with tube() and cap() stubbed out, and writes
the skeleton JSON. Seconds instead of minutes, so a bracing change can be
trialled against S4 before the real rebuild is paid for.

NOT a substitute for the real run: it proves nothing about interference, which
is machine_assembly.py's job, and it exports no geometry.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python skeleton_only.py <out.json>
"""
import json
import os
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

src = (SCRIPTS / "frame.py").read_text()
head, sep, _ = src.partition("\nframe = members[0][1]")
if not sep:
    raise SystemExit("frame.py no longer fuses at 'frame = members[0][1]'")

# Stub the two solid builders. Everything else, every check and every
# coordinate, runs exactly as written.
def stub(text: str, signature: str, body: str) -> str:
    """Replace one top-level def's body, keeping its signature line."""
    lines = text.split("\n")
    start = next(i for i, ln in enumerate(lines) if ln.startswith(signature))
    end = next(i for i in range(start + 1, len(lines))
               if lines[i] and not lines[i][0].isspace())
    return "\n".join(lines[:start + 1] + [body] + lines[end:])


head = stub(head, "def tube(", "    return None\n")
head = stub(head, "def cap(", '    members.append(("cap", None))\n')

ns: dict = {"__name__": "__main__", "__file__": str(SCRIPTS / "frame.py")}
cwd = Path.cwd()
os.chdir(SCRIPTS)
exec(compile(head, "frame.py", "exec"), ns)
os.chdir(cwd)

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("frame_members.trial.json")
out.write_text(json.dumps(
    {"revision": ns["revision"](), "members": ns["skeleton"],
     "supports": ns["supports"], "hopper_supports": ns["hopper_supports"],
     "rotor_pedestal_node_z": ns["ROTOR_PEDESTAL_NODE_Z"]}, indent=1) + "\n")
print(f"\n  {len(ns['skeleton'])} members -> {out}")
