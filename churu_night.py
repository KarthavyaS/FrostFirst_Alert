import json, urllib.request

LAT, LON = 28.30, 74.96
url = (
    "https://archive-api.open-meteo.com/v1/archive"
    f"?latitude={LAT}&longitude={LON}"
    "&start_date=2026-01-11&end_date=2026-01-13"
    "&hourly=temperature_2m&timezone=Asia%2FKolkata"
)
with urllib.request.urlopen(url, timeout=30) as r:
    d = json.load(r)

print("Grid elevation (m):", d.get("elevation"))
for t, temp in zip(d["hourly"]["time"], d["hourly"]["temperature_2m"]):
    if t[11:13] in ("21", "00", "03", "05", "06", "07"):
        print(t, temp, "°C")