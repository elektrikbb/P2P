import glob
import json
import statistics
from collections import defaultdict

files = sorted(glob.glob("p2p_USDT_MAD_BUY_*.json"))
if not files:
    raise FileNotFoundError("No p2p_USDT_MAD_BUY_*.json file found.")

latest_file = files[-1]
with open(latest_file, "r", encoding="utf-8") as f:
    snapshot = json.load(f)

ads = snapshot.get("data", [])

# Store (price, split_usdt, raw_usdt) per bank
bank_data = defaultdict(list)

for item in ads:
    adv = item.get("adv", {})
    price = float(adv.get("price", 0))
    surplus = float(adv.get("surplusAmount", 0))
    methods = adv.get("tradeMethods", [])

    if price <= 0 or not methods:
        continue

    # Deduplicate methods within the same ad
    unique_methods = {}
    for m in methods:
        ident = (m.get("identifier") or "Unknown").strip()
        name = (m.get("tradeMethodName") or ident).strip()
        if ident not in unique_methods:
            unique_methods[ident] = name

    split_usdt = surplus / len(unique_methods)

    for ident, name in unique_methods.items():
        bank_data[name].append((price, split_usdt, surplus))

rows = []
for bank, entries in bank_data.items():
    prices = [p for p, _, _ in entries]
    alloc_usdt = sum(u for _, u, _ in entries)
    raw_usdt = sum(r for _, _, r in entries)

    rows.append((
        bank,
        len(prices),
        min(prices),
        statistics.median(prices),
        statistics.mean(prices),
        max(prices),
        alloc_usdt,
        raw_usdt
    ))

# Sort by ad count descending
rows.sort(key=lambda x: x[1], reverse=True)

w_bank = max([len(r[0]) for r in rows] + [len("Payment Method")])
sep = f"+-{'-' * w_bank}-+-----+---------+---------+---------+---------+------------+------------+"

print(f"File: {latest_file} (Total Ads: {len(ads)})\n")
print(sep)
print(
    f"| {'Payment Method':<{w_bank}} | {'Ads':>3} | {'Min':>7} | {'Median':>7} | "
    f"{'Avg':>7} | {'Max':>7} | {'Alloc USDT':>10} | {'Raw USDT':>10} |"
)
print(sep)

for bank, count, p_min, p_med, p_avg, p_max, alloc_u, raw_u in rows:
    print(
        f"| {bank:<{w_bank}} | {count:>3} | {p_min:>7.3f} | {p_med:>7.3f} | "
        f"{p_avg:>7.3f} | {p_max:>7.3f} | {alloc_u:>10.1f} | {raw_u:>10.1f} |"
    )

print(sep)
