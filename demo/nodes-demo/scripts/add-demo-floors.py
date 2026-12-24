"""Adds the three demo floors (floors.example.json, without its `via`: the machines are on this computer's hc) to
factory/my/floors.json, through add_floor.init_floor, so a floor added here gets what an ordinary add gives it.
A floor that exists is skipped.
Usage: python3 -I add-demo-floors.py <building folder>   Prints one line per floor: added <id> / have <id>."""
import json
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
for floor in example:
    if floor["id"] in have:
        print("have", floor["id"])
        continue
    floor.pop("via", None)
    data["floors"].append(floor)
    target.write_text(json.dumps(data, indent=2) + "\n")
    add_floor.init_floor(building / "factory", floor["id"])
    print("added", floor["id"])
