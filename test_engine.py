import json
from engine import plan, build_message

FIELDS = [
    {"name": "A", "crop": "Mustard", "stage": "flowering",     "value": 90000, "hours": 4},
    {"name": "B", "crop": "Gram",    "stage": "pre_flowering", "value": 60000, "hours": 5},
    {"name": "C", "crop": "Mustard", "stage": "vegetative",    "value": 70000, "hours": 2},
    {"name": "D", "crop": "Gram",    "stage": "vegetative",    "value": 40000, "hours": 3},
]
night = json.load(open("night.json"))

def names(lst):
    return sorted(f["name"] for f in lst)

r = plan(FIELDS, night, 8)
assert r["alert"] and names(r["protect"]) == ["A", "C"], r
assert names(r["skipped"]) == ["B", "D"], r
risks = {f["name"]: f["risk"] for f in r["protect"] + r["skipped"]}
assert risks == {"A": 78750, "B": 42000, "C": 30625, "D": 17500}, risks

assert names(plan(FIELDS, night, 5)["protect"]) == ["A"]

warm = [{"time": h["time"], "temp": 10.0} for h in night]
assert plan(FIELDS, warm, 8)["alert"] is False
assert build_message(plan(FIELDS, warm, 8)) == ""

assert len(build_message(r)) <= 70, len(build_message(r))
print("all tests passed")