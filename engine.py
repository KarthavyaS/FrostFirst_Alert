import json
import sys
from itertools import combinations

sys.stdout.reconfigure(encoding="utf-8")

ALERT_TEMP = 4
STAGE_WEIGHT = {"flowering": 1.0, "pod": 0.9, "pre_flowering": 0.8,
                "vegetative": 0.5, "mature": 0.2}
CROP_HI = {"Mustard": "सरसों", "Gram": "चना"}

ALIASES = {"sarson": "mustard", "rapeseed": "mustard", "rai": "mustard", "सरसों": "mustard",
           "chana": "gram", "chickpea": "gram", "चना": "gram",
           "gehun": "wheat", "गेहूं": "wheat", "jau": "barley", "जौ": "barley"}

def check_crop(name):
    n = ALIASES.get(name.strip().lower(), name.strip().lower())
    if n in ("mustard", "gram"):
        return {"status": "sensitive",
                "text": f"{n.title()}: grown in Churu and named as frost-sensitive in IMD guidance. FrostFirst can rank it."}
    if n in ("wheat", "barley"):
        return {"status": "grown_not_listed",
                "text": f"{n.title()}: grown in Churu, but the frost advice we used does not name it. This does not prove it is safe. Ask your local agriculture officer."}
    return {"status": "unknown",
            "text": "We cannot confirm this crop. Ask your local KVK or agriculture officer. FrostFirst cannot rank it."}


def plan(fields, night, capacity_hours):
    cold_hours = sum(1 for h in night if h["temp"] <= ALERT_TEMP)
    lowest = min(h["temp"] for h in night)
    if cold_hours == 0:
        return {"alert": False, "lowest": lowest}

    exposure = min(1.0, cold_hours / 8)
    fields = [dict(f, risk=round(f["value"] * STAGE_WEIGHT[f["stage"]] * exposure))
              for f in fields]

    best = max(
        (c for r in range(len(fields) + 1)
           for c in combinations(fields, r)
           if sum(f["hours"] for f in c) <= capacity_hours),
        key=lambda c: sum(f["risk"] for f in c),
    )
    return {
        "alert": True,
        "lowest": lowest,
        "cold_hours": cold_hours,
        "protect": list(best),
        "skipped": [f for f in fields if f not in best],
        "rs_protected": sum(f["risk"] for f in best),
    }


def build_message(result, lang="hi"):
    if not result["alert"]:
        return ""
    if lang == "hi":
        crops = " और ".join(f'{CROP_HI[f["crop"]]} ({f["name"][-1]})' for f in result["protect"])
        return f'ठंड का खतरा! पहले {crops} बचाएं। शाम को हल्की सिंचाई।'
    crops = " and ".join(f'{f["crop"]} ({f["name"]})' for f in result["protect"])
    return (f'Cold risk tonight, low {result["lowest"]}C. '
            f'Protect first: {crops}. Give light evening irrigation.')


if __name__ == "__main__":
    FIELDS = [
        {"name": "Field A", "crop": "Mustard", "stage": "flowering",     "value": 90000, "hours": 4},
        {"name": "Field B", "crop": "Gram",    "stage": "pre_flowering", "value": 60000, "hours": 5},
        {"name": "Field C", "crop": "Potato",  "stage": "vegetative",    "value": 70000, "hours": 2},
        {"name": "Field D", "crop": "Gram",    "stage": "vegetative",    "value": 40000, "hours": 3},
    ]
    night = json.load(open("night.json"))
    result = plan(FIELDS, night, capacity_hours=8)
    print("Protect:", [f["name"] for f in result["protect"]])
    print("Skipped:", [f["name"] for f in result["skipped"]])
    hi = build_message(result, "hi")
    print(hi, "| length:", len(hi))
    print(build_message(result, "en"))