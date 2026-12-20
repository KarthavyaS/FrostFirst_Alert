# FrostFirst

**On a cold night, which field should a small farmer protect first?** FrostFirst answers that in Hindi or English and sends the alert by email and SMS.

- **Live demo:** https://site-h4okl3.amplify.app
- **Demo video:** [add YouTube link]
- **Android install (optional):** [add GitHub Releases link, or "open the live demo in Chrome, then Install app"]

## The problem
Rabi crops such as mustard and gram can be damaged on cold nights, and IMD cold wave guidance names both as frost-sensitive. A small farmer usually has limited labour and water. Example: a farmer has 4 fields that together need 14 hours of work to protect, but only 8 hours tonight. Which fields come first?

FrostFirst takes each field's crop, growth stage, value and the hours needed to protect it. It picks the set of fields that protects the most value within the hours available, and tells the farmer in a short Hindi message.

**Who uses it**
- **Farmer or family member:** opens the page, sees the plan and the alert
- **Operator or helper** (agriculture officer, KVK staff, village helper): enters a farmer's crops once and can send a real alert with the operator key

## What works today
- Planner: chooses the best set of fields under a labour-hour limit, and shows why (risk per field, hours, protected or skipped)
- Replay of a real cold night (Churu, 11-12 Jan 2026) and a live forecast mode
- Temperature chart for the night, with the 4°C alert level
- English and Hindi, mobile-first page, crops picked from lists
- "What to do tonight" card (light, frequent evening irrigation, per IMD advice; no chemical doses)
- Email (SES) and SMS (Twilio) alerts, WhatsApp share, saved fields (DynamoDB), a scheduled run (EventBridge)
- Last plan saved on the phone, so it can be shown again without internet (new plans need internet)
- Installable on a phone

## How the planner chooses
1. **Cold exposure** = hours at or below 4°C tonight, divided by 8 (maximum 1).
2. **Risk of a field** = crop value x stage weight x cold exposure.
   Stage weights (our assumptions): flowering 1.0, pod 0.9, before flowering 0.8, growing 0.5, maturing 0.2.
3. **Plan:** try every combination of fields that fits in the labour hours, and keep the one with the highest total risk protected. With at most 10 fields this is fast and fully explainable.

## Why Churu, and how we chose it
We started in south India (Ooty, Munnar, Kodaikanal) and found no frost to show. We then compared places using Open-Meteo's archive of daily minimum temperatures, November 2023 to February 2026 (`analysis/compare_places.py`).

| Place | Coldest day | Days at or below 4°C | Days at or below 2°C |
|---|---|---|---|
| Ooty | 6.0°C | 0 | 0 |
| Munnar | 9.0°C | 0 | 0 |
| Kodaikanal | 5.2°C | 0 | 0 |
| Bathinda | 1.7°C (22 Jan 2024) | 8 | 1 |
| **Churu** | **1.9°C (12 Jan 2026)** | **12** | **1** |
| Kullu | -9.2°C | 232 | 137 |

- **South India dropped:** never at or below 4°C in these three winters.
- **Kullu dropped:** its weather grid point probably reflects mountain terrain, not farmland (our judgement, not verified).
- **Churu chosen:** the most cold days among the places we compared, on flat land. Its grid elevation is 292 m.
- **Churu's district farm plan** treats frost and cold wave as occasional risks, which matches the data. Cold nights here are real but not every night.
- **Replay night:** hourly data showed 7 hours at or below 4°C and a lowest of 2.1°C on the night of 11-12 January 2026. It is saved as `night.json` (`analysis/churu_night.py`, `analysis/save_night.py`).
- **Crops:** the Churu district profile lists wheat, mustard, gram and barley as rabi crops. IMD guidance names mustard, rajmah and gram as frost-sensitive. The overlap is **mustard and gram**. Potato was removed because it is not listed for Churu in the sources we used.

Frost is rare in this data, so the demo replays a real past night to show an alert, and Live mode shows tonight's actual forecast, which often has no cold risk.

## AWS services
- **Amplify Hosting:** the web page
- **Lambda (Function URL):** planning, input checks, live forecast, sending alerts
- **DynamoDB:** saved fields
- **SES:** email alerts
- **EventBridge Scheduler:** scheduled alert run
- **Twilio** (outside AWS) sends the SMS. AWS SNS SMS was not used: on our account the messaging service available to us was email (SES).

## Architecture

```mermaid
flowchart LR
    U["Farmer / helper<br/>(phone or installed web app)"] --> A["AWS Amplify<br/>web page"]
    A -->|"HTTPS POST"| L["AWS Lambda<br/>(Function URL)"]
    E["EventBridge Scheduler<br/>(scheduled run)"] --> L
    L --> D[("DynamoDB<br/>saved fields")]
    L --> S["Amazon SES<br/>email alert"]
    L --> T["Twilio<br/>SMS alert (external)"]
    L -->|"Live mode"| W["Open-Meteo<br/>forecast"]
    N["night.json<br/>saved Churu night,<br/>11-12 Jan 2026"] --> L
    S --> M["Email inbox"]
    T --> P["Phone (SMS)"]
```

- **Replay mode** uses `night.json` (past weather fetched once from Open-Meteo's archive).
- **Live mode** asks Open-Meteo's forecast for tonight's temperatures in the Churu area.

## Repository layout
- `lambda_function.py`, `engine.py`, `night.json`: the Lambda package
- `web/`: the page (`index.html`, `manifest.json`, `sw.js`, icons)
- `analysis/`: scripts we used to choose the place and the replay night
- `tests/`: planner tests and checks against the deployed API

## Run locally
- Planner: `py engine.py` (reads `night.json`)
- Tests: `py -m tests.test_engine` (run from the repository root)
- Analysis scripts: `py analysis/compare_places.py` (needs internet)

## Security
The prototype uses a shared operator key stored in a Lambda environment variable. Without it, the API plans but never sends. The Farmer/Operator screen is a convenience, not a login. Real use needs Amazon Cognito sign-in, per-operator send limits and logging, and tighter IAM and CORS settings.

## Honest notes
- Fields, values and hours are sample data. Stage weights and the 4°C alert level are our assumptions, not crop science limits.
- Weather is reconstructed area data from Open-Meteo, not a farm sensor.
- No Churu-specific frost research was found. Advice comes from IMD and ICAR bulletins for north-west India.
- Not tested with real farmers. The Hindi text has not been reviewed by a native speaker.
- The Twilio trial reaches only a few verified test numbers.
- SMS needs only mobile signal in principle, but offline delivery was not tested.
- The scheduled run uses the saved night and sample fields.
- The installed app is a web page and needs internet to plan.

## Future work
- Register farmers' own phone numbers, with consent
- Amazon Cognito sign-in, per-operator send limits and logs, tighter IAM and CORS
- Live forecast and real farm data in a recurring nightly run
- Test offline SMS delivery, and add a second SMS provider
- Planning that works offline, using cached forecasts
- More crops and regions, with thresholds checked by agronomists
- Trial with farmers and KVK staff, and a native Hindi review (and other local languages)
- Station or sensor data in place of reconstructed area weather

## Sources
- IMD, cold wave and ground frost guide for agriculture: https://mausamaudit.imd.gov.in/raipur/docs/coldwave.pdf
- ICAR-CRIDA agromet bulletin, January 2023: https://icar-crida.res.in/WDU/archives/NAAS%20Bulletin-13-January-2023.pdf
- IMD press release on cold wave and rabi crops: https://internal.imd.gov.in/press_release/20211230_pr_1405.pdf
- Churu district profile, Rajasthan: https://foundation.rajasthan.gov.in/rf/pdf/Churu.pdf
- Churu industrial profile 2017-18: https://environment.rajasthan.gov.in/content/dam/industries/CI/pdf/2017-2018/IPS%20Churu.pdf
- Churu district contingency plan (ICAR KVK; open the Churu file): https://kvk.icar.gov.in/Contigencyplan/
- Weather data: Open-Meteo, https://open-meteo.com

## AI tools used
Claude (planning, code, debugging and writing help). ChatGPT (an early build roadmap, which we revised). [Add any other tool you used.]

## Credits and licence
- Weather data from Open-Meteo (follow their terms of use). SMS through Twilio's HTTP API. AWS SDK for Python (boto3).
- Code written by the team with AI assistance.
- Licence: MIT (see `LICENSE`).