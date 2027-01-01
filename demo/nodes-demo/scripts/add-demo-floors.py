"""Adds the three demo floors (floors.example.json, without its `via`: the machines are on this computer's hc) to
factory/my/floors.json, through add_floor.init_floor, so a floor added here gets what an ordinary add gives it.
A floor that exists is skipped.
Usage: python3 -I add-demo-floors.py <building folder>   Prints one line per floor: added <id> / have <id>."""
import json
import os
import sys
from pathlib import Path

building = Path(sys.argv[1])
sys.path.insert(0, str(building / "factory"))
import add_floor  # noqa: E402

mine = building / "factory" / "my"
mine.mkdir(parents=True, exist_ok=True)
target = mine / "floors.json"
data = json.loads(target.read_text()) if target.is_file() else {"floors": []}
have = {f["id"] for f in data["floors"]}
example = json.loads((Path(__file__).resolve().parent.parent / "floors.example.json").read_text())["floors"]
project = os.environ.get("COMPOSE_PROJECT_NAME") or os.environ.get("DEMO_PROJECT") or "nodes-floors"
prefix = os.environ.get("FLOORS_NODE_PREFIX", "")  # a test copy of the floors (floors-env.sh)
if prefix:
    real = [f["id"] for f in data["floors"] if f["id"] in {e["id"] for e in example} and not str(f.get("machine", "")).startswith(prefix)]
    if real:
        sys.exit(f"add-demo-floors: {building} already has {', '.join(real)} on other machines: run a test copy from a building of its own (SETUP_BUILDING=<checkout>)")
for floor in example:
    container = f"{project}-{floor['machine']}-1"  # FA-184: what sync-nodes.py writes into as root
    service, floor["machine"] = floor["machine"], prefix + floor["machine"]
    if floor["id"] in have:
        mine_now = next(f for f in data["floors"] if f["id"] == floor["id"])
        if mine_now.get("container", f"-{service}-1").endswith(f"-{service}-1") and mine_now.get("machine") == floor["machine"]:
            mine_now["container"] = container
            target.write_text(json.dumps(data, indent=2) + "\n")
        print("have", floor["id"])
        continue
    floor.pop("via", None)
    floor["container"] = container
    data["floors"].append(floor)
    target.write_text(json.dumps(data, indent=2) + "\n")
    add_floor.init_floor(building / "factory", floor["id"])
    print("added", floor["id"])
