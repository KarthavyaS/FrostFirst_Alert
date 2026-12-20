import os, re, json, time, base64, traceback, urllib.request, urllib.parse
from datetime import datetime, timedelta, timezone
import boto3
from engine import plan, build_message, STAGE_WEIGHT, CROP_HI, check_crop, ALERT_TEMP

ses = boto3.client("ses")
EMAIL = os.environ["EMAIL"]
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table("frostfirst-fields")      # saved fields, key: farm_id
farmers = dynamodb.Table("frostfirst-farmers")   # registered numbers, key: phone
MAX_REG = 5                                      # hackathon cap on registered numbers

FIELDS = [
    {"name": "A", "crop": "Mustard", "stage": "flowering",     "value": 90000, "hours": 4},
    {"name": "B", "crop": "Gram",    "stage": "pre_flowering", "value": 60000, "hours": 5},
    {"name": "C", "crop": "Mustard", "stage": "vegetative",    "value": 70000, "hours": 2},
    {"name": "D", "crop": "Gram",    "stage": "vegetative",    "value": 40000, "hours": 3},
]


def valid(fields):
    if not isinstance(fields, list) or not 1 <= len(fields) <= 10:
        return False
    for f in fields:
        if not (isinstance(f, dict)
                and isinstance(f.get("name"), str) and len(f["name"]) <= 20
                and f.get("crop") in CROP_HI
                and f.get("stage") in STAGE_WEIGHT
                and isinstance(f.get("value"), int) and 0 <= f["value"] <= 10_000_000
                and isinstance(f.get("hours"), int) and 1 <= f["hours"] <= 24):
            return False
    return True


def load_fields(farm_id):
    try:
        item = table.get_item(Key={"farm_id": farm_id}).get("Item")
        if item:
            return json.loads(item["fields_json"])
    except Exception:
        pass
    return FIELDS


def clean_phone(x):
    if not isinstance(x, str):
        return None
    n = re.sub(r"[ \-]", "", x)
    if re.fullmatch(r"[6-9]\d{9}", n):
        n = "+91" + n
    return n if re.fullmatch(r"\+91[6-9]\d{9}", n) else None


def mask(n):
    return n[:3] + "••••••" + n[-4:]


def registry_numbers():
    items = farmers.scan(ProjectionExpression="phone").get("Items", [])
    return sorted(i["phone"] for i in items)


def register(event):
    if event.get("consent") is not True:
        return {"error": "consent required"}
    n = clean_phone(event.get("phone"))
    if n is None:
        return {"error": "invalid phone"}
    nums = registry_numbers()
    if n not in nums and len(nums) >= MAX_REG:
        return {"error": "registry full"}
    farmers.put_item(Item={"phone": n, "consent": True, "ts": int(time.time()),
                           "lang": "hi" if event.get("lang") == "hi" else "en"})
    return {"registered": True}


def send_email(msg):
    ses.send_email(
        Source=EMAIL,
        Destination={"ToAddresses": [EMAIL]},
        Message={"Subject": {"Data": "FrostFirst alert", "Charset": "UTF-8"},
                 "Body": {"Text": {"Data": msg, "Charset": "UTF-8"}}},
    )


def send_sms(msg, to):
    sid, token = os.environ["TWILIO_SID"], os.environ["TWILIO_TOKEN"]
    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    data = urllib.parse.urlencode({"To": to, "From": os.environ["TWILIO_FROM"], "Body": msg}).encode()
    req = urllib.request.Request(url, data=data)
    req.add_header("Authorization", "Basic " + base64.b64encode(f"{sid}:{token}".encode()).decode())
    urllib.request.urlopen(req, timeout=10)


def live_night():
    url = ("https://api.open-meteo.com/v1/forecast?latitude=28.30&longitude=74.96"
           "&hourly=temperature_2m&timezone=Asia%2FKolkata&forecast_days=2")
    with urllib.request.urlopen(url, timeout=10) as r:
        d = json.load(r)
    ist = timezone(timedelta(hours=5, minutes=30))
    today = datetime.now(ist).date()
    start = f"{today}T21:00"
    end = f"{today + timedelta(days=1)}T08:00"
    return [{"time": t, "temp": v}
            for t, v in zip(d["hourly"]["time"], d["hourly"]["temperature_2m"])
            if start <= t <= end and v is not None]


def handle(event, context):
    scheduled = event.get("source") == "aws.events" and "body" not in event
    if event.get("body"):
        event = json.loads(event["body"])
    if scheduled:
        event = {"dry_run": False, "channel": "both", "lang": "hi", "capacity": 8}
        authorized = True
    else:
        key = os.environ.get("ADMIN_KEY", "")
        authorized = bool(key) and event.get("key") == key
        if not authorized:
            event["dry_run"] = True      # public callers can never send real messages

    fid = event.get("farm_id", "demo")
    farm_id = fid if isinstance(fid, str) and re.fullmatch(r"[A-Za-z0-9_-]{4,40}", fid) else "demo"

    action = event.get("action")
    if action == "check_crop":
        return check_crop(str(event.get("crop", ""))[:40])
    if action == "register":
        return register(event)
    if action == "registry":
        if not authorized:
            return {"error": "not allowed"}
        nums = registry_numbers()
        return {"count": len(nums), "max": MAX_REG, "numbers": [mask(n) for n in nums]}
    if action == "save_fields":
        if not valid(event.get("fields")):
            return {"error": "invalid fields"}
        table.put_item(Item={"farm_id": farm_id, "fields_json": json.dumps(event["fields"])})
        return {"saved": len(event["fields"])}

    night = json.load(open(os.path.join(os.path.dirname(__file__), "night.json")))
    source = "saved replay"
    if event.get("mode") == "live":
        try:
            night = live_night()
            source = "live forecast"
        except Exception:
            return {"error": "live forecast unavailable"}
        if not night:
            return {"error": "live forecast unavailable"}

    capacity = event.get("capacity", 8)
    if not isinstance(capacity, int) or not 1 <= capacity <= 24:
        return {"error": "invalid capacity"}
    fields = event.get("fields") or load_fields(farm_id)
    if not valid(fields):
        return {"error": "invalid fields"}

    result = plan(fields, night, capacity)
    msg = build_message(result, event.get("lang", "hi"))

    sent = {}
    sms_results = []
    if result["alert"] and not event.get("dry_run", True):
        channel = event.get("channel", "both")
        numbers = registry_numbers() or [os.environ["TO_PHONE"]]   # registered farmers, else demo number
        if channel in ("email", "both"):
            send_email(msg)
            sent["email"] = "sent"
        if channel in ("sms", "both"):
            ok = 0
            for n in numbers:
                try:
                    send_sms(msg, n)
                    ok += 1
                    sms_results.append({"to": mask(n), "ok": True})
                except Exception as e:
                    sms_results.append({"to": mask(n), "ok": False, "code": getattr(e, "code", None)})
            sent["sms"] = str(ok) + " of " + str(len(numbers))

    details = [dict(name=f["name"], crop=f["crop"], stage=f["stage"], hours=f["hours"],
                    risk=f["risk"], protected=True) for f in result.get("protect", [])]
    details += [dict(name=f["name"], crop=f["crop"], stage=f["stage"], hours=f["hours"],
                     risk=f["risk"], protected=False) for f in result.get("skipped", [])]
    cold = [h for h in night if h["temp"] <= ALERT_TEMP]
    low = min(night, key=lambda h: h["temp"])
    return {
        "alert": result["alert"],
        "message": msg,
        "protect": [f["name"] for f in result.get("protect", [])],
        "skipped": [f["name"] for f in result.get("skipped", [])],
        "sent": sent,
        "sms_results": sms_results,
        "capacity_used": capacity,
        "source": source,
        "lowest": result["lowest"],
        "details": sorted(details, key=lambda d: d["name"]),
        "cold_from": cold[0]["time"][11:16] if cold else None,
        "cold_to": cold[-1]["time"][11:16] if cold else None,
        "lowest_at": low["time"][11:16],
        "temps": [[h["time"][11:16], h["temp"]] for h in night],
        "alert_temp": ALERT_TEMP,
    }


def lambda_handler(event, context):
    try:
        return handle(event, context)
    except Exception:
        print(traceback.format_exc())
        return {"error": "server error"}