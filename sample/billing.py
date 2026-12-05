"""Make a GST invoice line for a customer's order. (Sample project from the post.)"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent
RATES = json.loads((HERE / "rates.json").read_text())


def customer_category(name: str) -> str:
    """Look up which GST category a customer bills under."""
    with open(HERE / "customers.csv", newline="") as f:
        for row in csv.DictReader(f):
            if row["name"] == name:
                return row["category"]
    raise KeyError(name)


def invoice(name: str, amount: float) -> str:
    """Return one invoice line with GST added at the customer's rate."""
    rate = RATES[customer_category(name)]
    gst = round(amount * rate / 100, 2)
    return f"{name}: Rs {amount} + GST {rate}% (Rs {gst}) = Rs {amount + gst}"


if __name__ == "__main__":
    print(invoice("Sharma Foods", 1000))
