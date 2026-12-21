"""Builds the synthetic AP ledger. The payee names are real companies; every amount,
invoice and date is invented for this demo (buyer: fictional "Harbor & Pine Ltd.")."""
import csv
import random
from datetime import date
from pathlib import Path

PAYEES = [  # id, payee name as typed in AP, category, annual spend USD
    ("P01", "Amazon Web Services", "Cloud hosting", 1_300_000),
    ("P02", "Whole Foods Market", "Office catering", 380_000),
    ("P03", "Twitch Interactive", "Developer-event streaming", 140_000),
    ("P04", "LinkedIn Corporation", "Recruiting", 680_000),
    ("P05", "GitHub", "Developer tools", 560_000),
    ("P06", "Nuance Communications", "Speech recognition", 250_000),
    ("P07", "Slack Technologies", "Collaboration", 420_000),
    ("P08", "Tableau Software", "BI", 380_000),
    ("P09", "Informatica", "Data integration", 520_000),
    ("P10", "Red Hat", "Linux support", 520_000),
    ("P11", "HashiCorp", "Infrastructure tooling", 410_000),
    ("P12", "VMware", "Virtualisation", 760_000),
    ("P13", "Splunk", "Log analytics", 640_000),
    ("P14", "Juniper Networks", "Network hardware", 480_000),
    ("P15", "Google Cloud", "Cloud hosting", 1_150_000),
    ("P16", "Mandiant", "Security services", 390_000),
    ("P17", "Twilio", "Messaging", 580_000),
    ("P18", "Segment", "Customer data", 450_000),
    ("P19", "Qualtrics", "Survey software", 300_000),
    ("P20", "Datadog", "Observability", 820_000),
]


def main(out=Path("data")):
    rng = random.Random(2026)
    out.mkdir(exist_ok=True)
    with open(out / "ledger.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["payee_id", "payee_name", "category", "annual_spend_usd"])
        w.writerows(PAYEES)
    rows = []
    for pid, name, _, total in PAYEES:
        weights = [rng.uniform(0.7, 1.3) for _ in range(12)]
        cents = [int(total * 100 * x / sum(weights)) for x in weights]
        cents[-1] += total * 100 - sum(cents)
        for m, c in enumerate(cents, 1):
            rows.append((f"{pid}-{m:02d}", pid, date(2026, m, rng.randint(3, 27)).isoformat(), c / 100))
    with open(out / "transactions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["invoice_id", "payee_id", "paid_on", "amount_usd"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
