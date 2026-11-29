import csv
import json
import sys
from collections import Counter


def inspect(path, sample=3):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    print("FILE:", path)
    print("COLUMNS:", reader.fieldnames)
    print("ROWS:", len(rows))
    for row in rows[:sample]:
        print(json.dumps(row, ensure_ascii=False))
    print("-" * 60)
    return reader.fieldnames, rows


if __name__ == "__main__":
    for p in sys.argv[1:]:
        fields, rows = inspect(p)
        for field in fields or []:
            values = [r.get(field, "") for r in rows]
            nonempty = [v for v in values if v]
            if 0 < len(set(nonempty)) <= 30:
                print(f"  {field}: {Counter(nonempty).most_common(20)}")
        print("=" * 60)