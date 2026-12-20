import json, os, sys, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
body = {"route": "q",
        "message": "ठंड का खतरा! पहले सरसों (A) बचाएं। शाम को हल्की सिंचाई।",
        "numbers": os.environ["F2S_NUMBER"]}   # 10 digits, no +91
req = urllib.request.Request(
    "https://www.fast2sms.com/dev/bulkV2", data=json.dumps(body).encode(),
    headers={"authorization": os.environ["F2S_KEY"], "Content-Type": "application/json"})
try:
    print(urllib.request.urlopen(req, timeout=20).read().decode())
except urllib.error.HTTPError as e:
    print(e.code, e.read().decode())