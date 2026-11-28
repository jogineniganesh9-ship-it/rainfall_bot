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
            page.wait_for_timeout(15000)
            page.mouse.wheel(0, 800)
            page.wait_for_timeout(5000)
            text = page.inner_text("body")
            if "No Data to Display" in text:
                return "NO_DATA"
            # Latest Reported Readings table lo first 3 rows ni teesuko
            # Pattern: Nov 28, 2026  0  - date tarvata value vasthundhi
            # 2026 ni value ga thesukokunda, date ki mundu / tarvata unna chinna number ni teesuko
            rows = re.findall(r"(Nov\s+\d{1,2},\s*2026)\s+([\d\.]+)", text)
            print(f"{name} Rows found: {rows}")
            if rows:
                # rows[0] = latest row = Nov 28, 0
                return rows[0]
            return None
        except Exception as e:
            print(f"{name} Error: {e}")
        finally:
            browser.close()
    return None

def get_openmeteo(lat, lon):
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=precipitation_sum&timezone=Asia%2FKolkata&start_date={today}&end_date={today}"
        r = requests.get(url, timeout=20).json()
        return r['daily']['precipitation_sum'][0]
    except:
        return None

def main():
    today_str = datetime.now().strftime("%d %b %Y")
    msg = f"🌧️ Daily Rainfall Report - Kadapa\n📅 Latest Available - {today_str}\n\n"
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
