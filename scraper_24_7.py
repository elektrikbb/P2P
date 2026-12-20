import json
import logging
import sqlite3
import time
from datetime import datetime, timezone
import requests

# --- CONFIGURATION ---
ASSET = "USDT"
FIAT = "MAD"
TRADE_TYPE = "BUY"
ROWS = 20
PAGE = 1

# Exact Binance API identifiers from your bank_count output
TARGET_BANKS = [
    "BMCEBank",              # BMCE Bank
    "AttijariwafaNational",  # Attijariwafa National Bank
    "cihmorocco",            # CIH Bank Morocco
    "simple",                # Simple
    "aibaridbank",           # Al Barid Bank
    "BANK",                  # Bank Transfer
]

CYCLE_INTERVAL_SEC = 60 * 5  # Run a full pass every 60 seconds
REQUEST_DELAY_SEC = 1.2   # Delay between individual bank requests (anti-rate-limit)
DB_FILE = "p2p_market.db"

BASE = "https://p2p." + "binance.com"
URL = BASE + "/bapi/c2c/v2/friendly/c2c/adv/search"

HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Origin": BASE,
    "Referer": f"{BASE}/en/trade/all-payments/{ASSET}?fiat={FIAT}",
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("scraper.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)


def init_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scraped_at_utc TEXT NOT NULL,
            bank_filter TEXT NOT NULL,
            rank_pos INTEGER NOT NULL,
            adv_no TEXT NOT NULL,
            user_no TEXT NOT NULL,
            nick_name TEXT,
            price REAL NOT NULL,
            surplus_amount REAL NOT NULL,
            tradable_quantity REAL NOT NULL,
            min_limit REAL NOT NULL,
            max_limit REAL NOT NULL,
            month_order_count INTEGER,
            month_finish_rate REAL,
            is_merchant INTEGER,
            all_methods TEXT
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_time_bank ON snapshots (scraped_at_utc, bank_filter)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_user_no ON snapshots (user_no)")
    conn.commit()
    return conn


def fetch_bank_page(session: requests.Session, bank_id: str) -> list:
    payload = {
        "asset": ASSET,
        "fiat": FIAT,
        "tradeType": TRADE_TYPE,
        "page": PAGE,
        "rows": ROWS,
        "payTypes": [bank_id],
        "publisherType": None,
    }

    resp = session.post(URL, json=payload, timeout=15)
    resp.raise_for_status()

    if not resp.text.strip():
        raise ValueError(f"Empty response body (HTTP {resp.status_code})")

    body = resp.json()
    if body.get("code") != "000000":
        raise ValueError(f"API error code={body.get('code')} msg={body.get('message')}")

    return body.get("data") or []


def run_cycle(conn: sqlite3.Connection, session: requests.Session):
    cycle_ts = datetime.now(timezone.utc).isoformat()
    cur = conn.cursor()
    total_inserted = 0

    for bank_id in TARGET_BANKS:
        try:
            ads = fetch_bank_page(session, bank_id)

            for rank, item in enumerate(ads, start=1):
                adv = item.get("adv", {})
                user = item.get("advertiser", {})
                methods = [
                    m.get("identifier", "")
                    for m in adv.get("tradeMethods", [])
                ]

                cur.execute("""
                    INSERT INTO snapshots (
                        scraped_at_utc, bank_filter, rank_pos, adv_no, user_no,
                        nick_name, price, surplus_amount, tradable_quantity,
                        min_limit, max_limit, month_order_count, month_finish_rate,
                        is_merchant, all_methods
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    cycle_ts,
                    bank_id,
                    rank,
                    adv.get("advNo"),
                    user.get("userNo"),
                    user.get("nickName"),
                    float(adv.get("price", 0)),
                    float(adv.get("surplusAmount", 0)),
                    float(adv.get("tradableQuantity", 0)),
                    float(adv.get("minSingleTransAmount", 0)),
                    float(adv.get("maxSingleTransAmount", 0)),
                    int(user.get("monthOrderCount", 0)),
                    float(user.get("monthFinishRate", 0)),
                    1 if user.get("userType") == "merchant" else 0,
                    json.dumps(methods),
                ))
                total_inserted += 1

            conn.commit()
            logging.info(f"[{bank_id}] Saved {len(ads)} ads")

        except Exception as e:
            logging.error(f"[{bank_id}] Failed: {e}")

        time.sleep(REQUEST_DELAY_SEC)

    logging.info(f"Cycle complete ({cycle_ts}) | Total rows saved: {total_inserted}")


def main():
    logging.info("Starting 24/7 Binance P2P scraper...")
    conn = init_db(DB_FILE)
    session = requests.Session()
    session.headers.update(HEADERS)

    while True:
        start_time = time.monotonic()
        try:
            run_cycle(conn, session)
        except Exception as fatal:
            logging.critical(f"Unexpected cycle error: {fatal}")
            # Recreate HTTP session in case connection pool went stale
            session.close()
            session = requests.Session()
            session.headers.update(HEADERS)

        elapsed = time.monotonic() - start_time
        sleep_time = max(1.0, CYCLE_INTERVAL_SEC - elapsed)
        time.sleep(sleep_time)


if __name__ == "__main__":
    main()
