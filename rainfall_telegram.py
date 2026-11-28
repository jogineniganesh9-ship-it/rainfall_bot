import os, re, requests
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

SENSORS = {
    "Vallur": "https://apwrims.ap.gov.in/mis/rainfall/summary/sensor?sourceOfData=AWS&locationHierarchy=ADMIN&locationLevel=STATION&startDate=20260601&endDate=20261128&cType=SENSOR&pType=STATION&timePeriod=monsoon&hierarchyId=RAINFALL_ADMIN&location=AP%23%236f86292b-dd9a-4987-bb8f-c3940263b349%26KADAPA%23%23false%26VALLUR%23%23false%26VALLUR%20Station1%23%231676",
    "Pendlimarri": "https://apwrims.ap.gov.in/mis/rainfall/summary/sensor?sourceOfData=AWS&locationHierarchy=ADMIN&locationLevel=STATION&startDate=20260601&endDate=20261128&cType=SENSOR&pType=STATION&timePeriod=monsoon&hierarchyId=RAINFALL_ADMIN&location=AP%23%236f86292b-dd9a-4987-bb8f-c3940263b349%26KADAPA%23%23false%26PENDLIMARRI%23%23false%26Pendlimarri_ARG%23%236352&viewType=ADMIN&component=RAINFALL",
    "Chennur": "https://apwrims.ap.gov.in/mis/rainfall/summary/sensor?sourceOfData=AWS&locationHierarchy=ADMIN&locationLevel=STATION&startDate=20260601&endDate=20261128&cType=SENSOR&pType=STATION&timePeriod=monsoon&hierarchyId=RAINFALL_ADMIN&location=AP%23%236f86292b-dd9a-4987-bb8f-c3940263b349%26KADAPA%23%23false%26CHENNUR%23%23false%26chennur_ARG%23%236345&viewType=ADMIN&component=RAINFALL",
}

COORDS = {
    "Vallur": (14.56998, 78.71224),
    "Pendlimarri": (14.44293, 78.63903),
    "Chennur": (14.56292, 78.80166),
}

def get_apwrims_for(name, url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            page.goto(url, timeout=60000)
            # Table load avvadaniki 30 sec wait + scroll
            for i in range(6):
                page.wait_for_timeout(5000)
                page.mouse.wheel(0, 800)
                text = page.inner_text("body")
                if "Latest" in text and "Nov" in text:
                    break
            text = page.inner_text("body")
            print(f"--- {name} PAGE TEXT START ---")
            print(text[:8000])
            print(f"--- {name} PAGE TEXT END ---")
            if "No Data to Display" in text:
                return "NO_DATA"
            # Table lo date + value ni vetuku - 28 Nov 2026 lanti pattern
            rows = re.findall(r"(\d{1,2}\s+Nov\s+2026)\s*\n?\s*([\d\.]+)", text)
            print(f"{name} Found rows: {rows}")
            if rows:
                return rows[0]
            # Backup: Nov 28 ... 0 laaga unte
            rows2 = re.findall(r"Nov\s+28.*?([\d\.]+)", text)
            print(f"{name} Backup rows: {rows2}")
            if rows2:
                return ("28 Nov 2026", rows2[0])
        except Exception as e:
            print(f"{name} Error: {e}")
        finally:
            browser.close()
    return None

def get_openmeteo(lat, lon):
    try:
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=precipitation_sum&timezone=Asia%2FKolkata&start_date={yesterday}&end_date={yesterday}"
        r = requests.get(url, timeout=20).json()
        return r['daily']['precipitation_sum'][0]
    except:
        return None

def main():
    date_str = (datetime.now() - timedelta(days=1)).strftime("%d %b %Y")
    msg = f"🌧️ Daily Rainfall Report - Kadapa\n📅 {date_str}\n\n"
    for name, url in SENSORS.items():
        data = get_apwrims_for(name, url)
        if data == "NO_DATA":
            ap_str = "No Data - Sensor Offline"
        elif data:
            ap_str = f"{data[1]} mm ({data[0]})"
        else:
            ap_str = "N/A"
        lat, lon = COORDS[name]
        om = get_openmeteo(lat, lon)
        msg += f"{name}:\n  APWRIMS: {ap_str}\n  Open-Meteo: {om} mm\n"
    print(msg)
    requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": msg})

if __name__ == "__main__":
    main()
