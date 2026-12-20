from datetime import timedelta, datetime, timezone
import traceback
import os, json, base64, urllib.request, urllib.parse, boto3
from engine import plan, build_message, STAGE_WEIGHT, CROP_HI, check_crop, ALERT_TEMP
import re

ses = boto3.client("ses")
EMAIL = os.environ["EMAIL"]
table = boto3.resource("dynamodb").Table("frostfirst-fields")
# FARM_ID = "demo"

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

FIELDS = [
    {"name": "Field A", "crop": "Mustard", "stage": "flowering",     "value": 90000, "hours": 4},
    {"name": "Field B", "crop": "Gram",    "stage": "pre_flowering", "value": 60000, "hours": 5},
    {"name": "Field C", "crop": "Potato",  "stage": "vegetative",    "value": 70000, "hours": 2},
    {"name": "Field D", "crop": "Gram",    "stage": "vegetative",    "value": 40000, "hours": 3},
]

def send_email(msg):
    ses.send_email(
        Source=EMAIL,
        Destination={"ToAddresses": [EMAIL]},
        Message={"Subject": {"Data": "FrostFirst alert", "Charset": "UTF-8"},
                 "Body": {"Text": {"Data": msg, "Charset": "UTF-8"}}},
    )

# def send_sms(msg):
#     key = os.environ["f2s_key"]
#     number = os.environ["f2s_number"]  # 10 digits, no +91
#     body = {"route": "q", "message": msg, "numbers": number}
#     req = urllib.request.Request(
#         "https://www.fast2sms.com/dev/bulkV2",
#         data=json.dumps(body).encode(),
#         headers={"authorization": key, "Content-Type": "application/json"},
#     )
#     urllib.request.urlopen(req, timeout=10)

def send_sms(msg):
    sid, token = os.environ["TWILIO_SID"], os.environ["TWILIO_TOKEN"]
    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    data = urllib.parse.urlencode({"To": os.environ["TO_PHONE"],
                                   "From": os.environ["TWILIO_FROM"],
                                   "Body": msg}).encode()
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
    elif event.get("key") != os.environ.get("ADMIN_KEY"):
        event["dry_run"] = True
    if event.get("action") == "check_crop":
        return check_crop(str(event.get("crop", ""))[:40])
    fid = event.get("farm_id", "demo")

    farm_id = fid if isinstance(fid, str) and re.fullmatch(r"[A-Za-z0-9_-]{4,40}", fid) else "demo"

    if event.get("action") == "save_fields":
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

    if result["alert"] and not event.get("dry_run", True):
        channel = event.get("channel", "both")
        if channel in ("email", "both"):
            send_email(msg); sent["email"] = "sent"
        if channel in ("sms", "both"):
            send_sms(msg); sent["sms"] = "sent"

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
        err = traceback.format_exc()
        print(err)
        return {"error": "server error", "detail": err[-500:]}