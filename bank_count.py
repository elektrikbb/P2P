import glob
import json
from collections import Counter

files = sorted(glob.glob("p2p_USDT_MAD_BUY_*.json"))
if not files:
    raise FileNotFoundError("No p2p_USDT_MAD_BUY_*.json file found.")

latest_file = files[-1]
with open(latest_file, "r", encoding="utf-8") as f:
    snapshot = json.load(f)

ads = snapshot.get("data", [])
total_ads = len(ads)

counts = Counter()
for item in ads:
    for method in item.get("adv", {}).get("tradeMethods", []):
        name = (method.get("tradeMethodName") or "Unknown").strip()
        ident = (method.get("identifier") or "Unknown").strip()
        counts[(name, ident)] += 1

rows = []
for (name, ident), count in counts.most_common():
    pct = (count / total_ads * 100) if total_ads else 0
    rows.append((name, ident, str(count), f"{pct:.1f}%"))

# Dynamically calculate column widths based on actual data
w_name = max([len(r[0]) for r in rows] + [len("Payment Method")])
w_ident = max([len(r[1]) for r in rows] + [len("API Identifier")])

sep = f"+-{'-' * w_name}-+-{'-' * w_ident}-+-------+----------+"
print(f"File: {latest_file} (Total Ads: {total_ads})\n")
print(sep)
print(f"| {'Payment Method':<{w_name}} | {'API Identifier':<{w_ident}} | {'Count':>5} | {'% of Ads':>8} |")
print(sep)

for name, ident, count, pct in rows:
    print(f"| {name:<{w_name}} | {ident:<{w_ident}} | {count:>5} | {pct:>8} |")

print(sep)
