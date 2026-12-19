# FrostFirst_Alert

Tells small farmers which field to protect first on a cold night, and sends the alert by email and SMS in Hindi.

## Problem
On a cold night in north India's winter, a farmer may not have enough hours or labour to protect every field. FrostFirst picks the best set to protect.

## What it does
- Takes fields (crop, stage, value, hours to protect) and tonight's labour hours
- Replays a real past night: Churu, 11-12 Jan 2026 (reconstructed weather from Open-Meteo)
- Picks the set of fields that protects the most value within the hours
- Sends a short Hindi alert by email and SMS
- Runs automatically on a schedule

## AWS services
- **Lambda** (Function URL): planning, validation, alerts
- **DynamoDB**: saved fields per browser
- **SES**: email alerts
- **EventBridge Scheduler**: automatic nightly run
- **Amplify Hosting**: web page
- SMS goes through Twilio, called from Lambda

## How it works
Page -> Lambda URL -> engine (rank fields) -> email (SES) + SMS (Twilio)
EventBridge -> Lambda -> same path

## Sources
- IMD, cold wave and ground frost guide for agriculture (irrigation, sulphur and thiourea advice): https://mausamaudit.imd.gov.in/raipur/docs/coldwave.pdf
- ICAR-CRIDA agromet bulletin (thiourea for mustard, potato, gram): https://icar-crida.res.in/WDU/archives/NAAS%20Bulletin-13-January-2023.pdf
- IMD press release (cold wave impact on rabi crops): https://internal.imd.gov.in/press_release/20211230_pr_1405.pdf
- Churu district profile, Rajasthan (rabi crops): https://foundation.rajasthan.gov.in/rf/pdf/Churu.pdf
- Churu industrial profile 2017-18 (barley listed): https://environment.rajasthan.gov.in/content/dam/industries/CI/pdf/2017-2018/IPS%20Churu.pdf
- Churu district farm plan (ICAR KVK contingency plan): https://kvk.icar.gov.in/Contigencyplan/
- Weather data: Open-Meteo, https://open-meteo.com

## What works today
- Ranks fields to protect under a labour-hour limit, in English and Hindi
- Replay of a real cold night (Churu, 11–12 Jan 2026) and a live forecast mode
- Email (SES) and SMS (Twilio) alerts, a scheduled run (EventBridge), saved fields (DynamoDB)
- Mobile-friendly page, installable on a phone

## Scope and next steps
- **Prototype data:** fields, values and hours are samples. Stage weights and the 4°C alert level are our assumptions, not crop science limits. Weather is reconstructed area data, not a farm sensor. Not tested with real farmers, and the Hindi text is not yet reviewed by a native speaker.
- **Crops:** mustard and gram only (grown in Churu, named frost-sensitive in IMD guidance). No Churu-specific frost research found. Alerts contain no chemical doses, so farmers should follow their local agriculture officer.
- **SMS:** sent through Twilio, not AWS SNS. [Account setup was email only / exact SNS message.] Twilio trial reaches only a few verified numbers, so registering farmers' own numbers is next. SMS needs only mobile signal in principle, but offline delivery is untested.
- **Scheduled run:** uses the saved night and sample fields. Live forecasts and real farm data in the scheduled run are next.
- **Security:** the operator key is a hackathon shortcut, and real use needs sign-in and tighter IAM and CORS settings. The installed app is a web page and needs internet to plan.
  
## AI tools used
Claude was used for planning, code and debugging help.

## Run locally
`py engine.py` (uses night.json)

## Who it is for
- Farmers receive the alert as an SMS.
- A helper (agriculture officer, KVK staff, village helper) enters the farmer's crops once.
- An operator runs the nightly alert service.
Not yet tested with real farmers.
Future work: register each farmer's phone number, and fetch live forecasts for the nightly run.

Demo note: alerts go to a few verified test numbers (Twilio trial). Registering farmers' own numbers, and sign-in for operators, are future work.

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

- **Replay mode** uses `night.json` (past weather, fetched once from Open-Meteo's archive).
- **Live mode** asks Open-Meteo's forecast for tonight's temperatures in the Churu area.
- Real alerts need an operator key kept in a Lambda environment variable.

## Credits and licences
- Weather: Open-Meteo (check their terms and credit them as they require).
- Crop and cold-wave advice: IMD and ICAR bulletins and the Churu district profile (see Sources).
- Libraries: boto3 (AWS). SMS via Twilio's HTTP API.
- Code: written with AI assistance (see AI tools).
- Licence: MIT.
