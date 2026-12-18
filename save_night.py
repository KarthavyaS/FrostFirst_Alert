import json, urllib.request

LAT, LON = 28.30, 74.96
url = (
    "https://archive-api.open-meteo.com/v1/archive"
    f"?latitude={LAT}&longitude={LON}"
    "&start_date=2026-01-11&end_date=2026-01-12"
    "&hourly=temperature_2m&timezone=Asia%2FKolkata"
)
with urllib.request.urlopen(url, timeout=30) as r:
    d = json.load(r)

night = [
    {"time": t, "temp": temp}
    for t, temp in zip(d["hourly"]["time"], d["hourly"]["temperature_2m"])
    if "2026-01-11T21:00" <= t <= "2026-01-12T08:00"
]

with open("night.json", "w") as f:
    json.dump(night, f, indent=2)

for limit in (4, 3, 2):
    hrs = sum(1 for h in night if h["temp"] <= limit)
    print(f"Hours at or below {limit}°C:", hrs)
print("Lowest:", min(h["temp"] for h in night))