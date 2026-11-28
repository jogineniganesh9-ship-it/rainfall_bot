import os, re, requests
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

ist = timezone(timedelta(hours=5, minutes=30))
today = datetime.now(ist)
yesterday = today - timedelta(days=1)

start = yesterday.strftime("%Y%m%d")
end = today.strftime("%Y%m%d")
date_display = yesterday.strftime("%d %b %Y")

BASE = "https://apwrims.ap.gov.in/mis/rainfall/summary/sensor?sourceOfData=AWS&locationHierarchy=ADMIN&locationLevel=STATION&cType=SENSOR&pType=STATION&timePeriod=monsoon&hierarchyId=RAINFALL_ADMIN"

STATIONS = {
    "Vallur": {
        "apwrims_loc": "AP%23%236f86292b-dd9a-4987-bb8f-c3940263b349%26KADAPA%23%23false%26VALLUR%23%23false%26VALLUR%20Station1%23%231676",
        "lat": 14.56, "lon": 78.62
    },
    "Pendlimarri": {
        "apwrims_loc": "AP%23%236f86292b-dd9a-4987-bb8f-c3940263b349%26KADAPA%23%23false%26PENDLIMARRI%23%23false%26Pendlimarri_ARG%23%236352",
        "lat": 14.55, "lon": 78.52
    },
    "Chennur": {
        "apwrims_loc": "AP%23%236f86292b-dd9a-4987-bb8f-c3940263b349%26KADAPA%23%23false%26CHENNUR%23%23false%26chennur_ARG%23%236345",
        "lat": 14.56, "lon": 78.80
    },
}

def get_openmeteo(lat, lon):
    try:
        r = requests.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": lat, "longitude": lon,
            "daily": "precipitation_sum",
            "start_date": yesterday.strftime("%Y-%m-%d"),
            "end_date": yesterday.strftime("%Y-%m-%d"),
            "timezone": "Asia/Kolkata"
        }, timeout=20)
        v = r.json()["daily"]["precipitation_sum"][0]
        return round(v, 1) if v is not None else 0.0
    except:
        return 0.0

def get_apwrims_all():
    results = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        for name, info in STATIONS.items():
            try:
                url = f"{BASE}&startDate={start}&endDate={end}&location={info['apwrims_loc']}"
                page.goto(url, timeout=60000)
                page.wait_for_timeout(8000)
                body = page.inner_text("body")
                print(f"{name} page:", body[:2000])
                nums = re.findall(r"(\d+\.\d+)", body)
                nums = [float(x) for x in nums if 0 <= float(x) < 500]
                results[name] = nums[-1] if nums else 0.0
            except Exception as e:
                print(f"APWRIMS fail {name}: {e}")
                results[name] = None
        browser.close()
    return results

apwrims_vals = get_apwrims_all()
lines = []
for name, info in STATIONS.items():
    om = get_openmeteo(info["lat"], info["lon"])
    ap = apwrims_vals.get(name)
    ap_str = f"{ap} mm" if ap is not None else "N/A"
    lines.append(f"*{name}:*\n  APWRIMS: {ap_str}\n  Open-Meteo: {om} mm")

msg = f"""🌧️ *Daily Rainfall Report - Kadapa*
📅 {date_display}

{chr(10).join(lines)}

ℹ️ APWRIMS = Official AWS Data
ℹ️ Open-Meteo = Backup Estimate
"""
requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
    json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"})
print(msg)
