import json, sys, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
URL = "https://37ykcnsem4kwofi5ybgomrgxkm0xagtn.lambda-url.ap-southeast-2.on.aws/"

for cap in (8, 5):
    req = urllib.request.Request(
        URL, data=json.dumps({"capacity": cap}).encode(),
        headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=20))
    print(cap, "->", r["protect"], "| capacity_used:", r.get("capacity_used"))
    print(r["message"], "| length:", len(r["message"]))