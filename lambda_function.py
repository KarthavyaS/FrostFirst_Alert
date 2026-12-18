import os, json, base64, urllib.request, urllib.parse, boto3
from engine import plan, build_message

ses = boto3.client("ses")
EMAIL = os.environ["EMAIL"]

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

def send_sms(msg):
    sid, token = os.environ["TWILIO_SID"], os.environ["TWILIO_TOKEN"]
    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    data = urllib.parse.urlencode({"To": os.environ["TO_PHONE"],
                                   "From": os.environ["TWILIO_FROM"],
                                   "Body": msg}).encode()
    req = urllib.request.Request(url, data=data)
    req.add_header("Authorization", "Basic " + base64.b64encode(f"{sid}:{token}".encode()).decode())
    urllib.request.urlopen(req, timeout=10)

def lambda_handler(event, context):
    night = json.load(open(os.path.join(os.path.dirname(__file__), "night.json")))
    capacity = event.get("capacity", 8)
    result = plan(event.get("fields", FIELDS), night, capacity)
    msg = build_message(result, event.get("lang", "hi"))
    sent = {}
    if result["alert"] and not event.get("dry_run", True):
        channel = event.get("channel", "both")
        if channel in ("email", "both"):
            send_email(msg); sent["email"] = "sent"
        if channel in ("sms", "both"):
            send_sms(msg); sent["sms"] = "sent"
    return {
        "alert": result["alert"],
        "message": msg,
        "protect": [f["name"] for f in result.get("protect", [])],
        "skipped": [f["name"] for f in result.get("skipped", [])],
        "sent": sent,
    }