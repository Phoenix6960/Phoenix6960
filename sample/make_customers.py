"""Write sample/customers.csv: 150 made-up customers, Sharma Foods first.
Fixed random seed, so everyone gets the same file. (From the post.)"""
import random
from pathlib import Path

SURNAMES = ["Sharma", "Gupta", "Kumar", "Patel", "Reddy", "Iyer", "Nair", "Das", "Singh", "Joshi",
            "Mehta", "Rao", "Pillai", "Bose", "Khan", "Verma", "Shetty", "Menon", "Chopra", "Agarwal"]
KINDS = {"restaurant": ["Foods", "Dhaba", "Caterers", "Kitchen", "Bhojanalay"],
         "grocery": ["Kirana", "Stores", "Mart", "Provisions"],
         "medicines": ["Medicals", "Pharma", "Chemists"],
         "electronics": ["Electronics", "Mobiles", "Digital"]}
CITIES = ["Pune", "Indore", "Kochi", "Bengaluru", "Jaipur", "Lucknow", "Nagpur", "Surat",
          "Mysuru", "Bhopal", "Vizag", "Coimbatore"]

random.seed(7)
rows = [("Sharma Foods", "restaurant", "Pune")]
seen = {"Sharma Foods"}
while len(rows) < 150:
    category = random.choice(list(KINDS))
    name = f"{random.choice(SURNAMES)} {random.choice(KINDS[category])}"
    if name not in seen:
        seen.add(name)
        rows.append((name, category, random.choice(CITIES)))

lines = ["name,category,city"] + [",".join(row) for row in rows]
(Path(__file__).parent / "customers.csv").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
