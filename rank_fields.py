import json
from itertools import combinations

ALERT_TEMP = 4          # our own setting, not a crop science limit
CAPACITY_HOURS = 5      # labour/irrigation hours available tonight (sample)
STAGE_WEIGHT = {        # our assumptions, state this in the README
    "flowering": 1.0, "pod": 0.9, "pre_flowering": 0.8,
    "vegetative": 0.5, "mature": 0.2,
}

FIELDS = [  # sample fields, not real farm data
    {"name": "Field A", "crop": "Mustard", "stage": "flowering",     "value": 90000, "hours": 4},
    {"name": "Field B", "crop": "Gram",    "stage": "pre_flowering", "value": 60000, "hours": 5},
    {"name": "Field C", "crop": "Potato",  "stage": "vegetative",    "value": 70000, "hours": 2},
    {"name": "Field D", "crop": "Gram",    "stage": "vegetative",    "value": 40000, "hours": 3},
]

night = json.load(open("night.json"))
cold_hours = sum(1 for h in night if h["temp"] <= ALERT_TEMP)
lowest = min(h["temp"] for h in night)

if cold_hours == 0:
    print("No alert tonight.")
    raise SystemExit

exposure = min(1.0, cold_hours / 8)
for f in FIELDS:
    f["risk"] = round(f["value"] * STAGE_WEIGHT[f["stage"]] * exposure)

print(f"Cold hours (<= {ALERT_TEMP}C): {cold_hours}, lowest {lowest}C")
print("\nRisk per field (Rs at risk, hours to protect):")
for f in sorted(FIELDS, key=lambda f: f["risk"] / f["hours"], reverse=True):
    print(f'{f["name"]} {f["crop"]} ({f["stage"]}): Rs {f["risk"]}, {f["hours"]} h')

best = max(
    (c for r in range(len(FIELDS) + 1)
       for c in combinations(FIELDS, r)
       if sum(f["hours"] for f in c) <= CAPACITY_HOURS),
    key=lambda c: sum(f["risk"] for f in c),
)

print(f"\nBest plan with {CAPACITY_HOURS} hours:")
for f in best:
    print(f'- Protect {f["name"]} ({f["crop"]}, {f["stage"]})')
print("Rs protected:", sum(f["risk"] for f in best))
print("Left unprotected:", [f["name"] for f in FIELDS if f not in best])