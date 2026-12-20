import json, os, sys, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
URL = "https://37ykcnsem4kwofi5ybgomrgxkm0xagtn.lambda-url.ap-southeast-2.on.aws/"

body = {"capacity": 8, "dry_run": False, "channel": "both", "lang": "hi",
        "key": os.environ["ADMIN_KEY"], "farm_id": "test-farm-1",
        "fields": [
            {"name": "Field A", "crop": "Mustard", "stage": "flowering", "value": 90000, "hours": 4},
            {"name": "Field C", "crop": "Potato", "stage": "vegetative", "value": 70000, "hours": 2},
        ]}
req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                             headers={"Content-Type": "application/json"})
r = json.load(urllib.request.urlopen(req, timeout=30))
print(r["protect"], r["sent"])