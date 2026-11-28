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

def get_apwrims_for(name, url, target_date):
    # target_date like "28 Nov 2026"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            page.goto(url, timeout=60000)
            for i in range(6):
                page.wait_for_timeout(5000)
                page.mouse.wheel(0, 800)
                if "No Data to Display" in page.inner_text("body"):
                    return "NO_DATA"
                # Table rows unnaya chudu
                rows = page.locator("table tr").all()
                if len(rows) > 2:
                    break
            
            # Table ni row by row chaduvu
            rows = page.locator("table tr").all()
            print(f"{name} total table rows: {len(rows)}")
            for row in rows:
                cells = row.locator("td").all_inner_texts()
                if not cells:
                    continue
                # cells example: ['28 Nov 2026', '0', '0', ...] or ['28 Nov 2026', '0 mm']
                row_text = " | ".join(cells)
                print(f"{name} ROW: {row_text}")
                # Ee row lo target date undha?
                if target_date in row_text or target_date.replace(" 2026","") in row_text:
                    # First cell = date, second cell = rainfall - Year ni kakunda
                    # Cells lo numbers vetuku, kani 2026 ni skip chey
                    for c in cells[1:]:
                        c = c.strip()
                        # 0, 0.0, 12.5 lanti values matrame - 2026 kadhu
                        if re.match(r"^\d+(\.\d+)?$", c) and c != "2026":
                            return (target_date, c)
                    # Cells lo date + value kalisi unte
                    # Ex: "28 Nov 2026 0" -> last number teesuko
                    nums = re.findall(r"\b\d+(\.\d+)?\b", row_text)
                    # nums lo 28, 2026 ni thesey
                    vals = [n for n in nums if n not in ["28", "2026", "27"]]
                    if vals:
                        return (target_date, vals[-1])
            return None
        except Exception as e:
            print(f"{name} Error: {e}")
        finally:
            browser.close()
    return None

def get_openmeteo(lat, lon, target):
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=precipitation_sum&timezone=Asia%2FKolkata&start_date={target}&end_date={target}"
        r = requests.get(url, timeout=20).json()
        return r['daily']['precipitation_sum'][0]
    except:
        return None

def main():
    yesterday = datetime.now() - timedelta(days=1)
    target_date = yesterday.strftime("%d %b %Y")  # 27 Nov 2026
    target_api = yesterday.strftime("%Y-%m-%d")
    msg = f"🌧️ Daily Rainfall Report - Kadapa\n📅 {target_date}\n\n"
    for name, url in SENSORS.items():
        data = get_apwrims_for(name, url, target_date)
        if data == "NO_DATA":
            ap_str = "No Data - Sensor Offline"
        elif data:
            ap_str = f"{data[1]} mm ({data[0]})"
        else:
            ap_str = "N/A"
        lat, lon = COORDS[name]
        om = get_openmeteo(lat, lon, target_api)
        msg += f"{name}:\n  APWRIMS: {ap_str}\n  Open-Meteo: {om} mm\n"
    print(msg)
    requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": msg})

if __name__ == "__main__":
    main()
