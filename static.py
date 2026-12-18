import json
import time
from datetime import datetime, timezone
import requests

BASE = "https://p2p." + "binance.com"
PATH = "/bapi/c2c/v2/friendly/c2c/adv/search"
URL = BASE + PATH

HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Origin": BASE,
    "Referer": BASE + "/en/trade/all-payments/USDT?fiat=MAD"
}

def fetch_p2p_buy(asset="USDT", fiat="MAD", max_pages=5, rows=20, delay_sec=1.0):
    scraped_at = datetime.now(timezone.utc).isoformat()
    ads_list = []
    seen_adv_nos = set()

    for page in range(1, max_pages + 1):
        payload = {
            "asset": asset,
            "fiat": fiat,
            "tradeType": "BUY",
            "page": page,
            "rows": rows,
            "payTypes": [],
            "publisherType": None
        }

        try:
            response = requests.post(URL, json=payload, headers=HEADERS, timeout=15)
            response.raise_for_status()
            if not response.text.strip():
                print(f"[BUY] Empty response at page {page} (HTTP {response.status_code})")
                break
            body = response.json()
        except Exception as e:
            print(f"[BUY] Page {page} request failed: {e}")
            break

        ads = body.get("data") or []
        total_available = body.get("total", 0)

        if not ads:
            print(f"[BUY] No more ads at page {page}. Stopping.")
            break

        for item in ads:
            adv_no = item["adv"]["advNo"]
            if adv_no in seen_adv_nos:
                continue
            seen_adv_nos.add(adv_no)

            item["scraped_at_utc"] = scraped_at
            item["page_found"] = page
            ads_list.append(item)

        print(f"[BUY] Page {page}/{max_pages} | Collected: {len(ads_list)}/{total_available}")

        if len(ads_list) >= total_available:
            break

        time.sleep(delay_sec)

    return {
        "scraped_at_utc": scraped_at,
        "asset": asset,
        "fiat": fiat,
        "tradeType": "BUY",
        "count": len(ads_list),
        "data": ads_list
    }

if __name__ == "__main__":
    snapshot = fetch_p2p_buy(asset="USDT", fiat="MAD", max_pages=5, rows=20, delay_sec=1.0)

    filename = f"p2p_{snapshot['asset']}_{snapshot['fiat']}_BUY_{int(time.time())}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)

    print(f"\nSaved {snapshot['count']} BUY ads to {filename}")
