import json, sys, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
URL = "https://37ykcnsem4kwofi5ybgomrgxkm0xagtn.lambda-url.ap-southeast-2.on.aws/"

def call(body):
    req = urllib.request.Request(
        URL, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=20))

fields = [
    {"name": "Field A", "crop": "Gram",    "stage": "flowering", "value": 50000, "hours": 3},
    {"name": "Field B", "crop": "Mustard", "stage": "vegetative", "value": 90000, "hours": 4},
]
print(call({"action": "save_fields", "fields": fields}))
print(call({"capacity": 8})["protect"])
print(call({"action": "save_fields", "fields": [{"name": "x"}]}))