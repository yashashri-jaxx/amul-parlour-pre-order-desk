import argparse
import csv
import os
from app.triage import triage_complaint


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--with-rule", action="store_true")
    args = parser.parse_args()

    if args.with_rule:
        os.environ["TRIAGE_EXTRA_RULE"] = "on"
    else:
        os.environ.pop("TRIAGE_EXTRA_RULE", None)

    total = 0
    category_correct = 0
    priority_correct = 0
    both_correct = 0
    wrong_category_ids = []

    with open("seed_data/complaints.csv", newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            result = triage_complaint(row["text"])

            total += 1
            category_ok = result["category"] == row["true_category"]
            priority_ok = result["priority"] == row["true_priority"]

            if category_ok:
                category_correct += 1
            else:
                wrong_category_ids.append(row["id"])

            if priority_ok:
                priority_correct += 1

            if category_ok and priority_ok:
                both_correct += 1

    print(f"Total complaints: {total}")
    print(f"Category accuracy: {category_correct}/{total} = {category_correct / total:.4f}")
    print(f"Priority accuracy: {priority_correct}/{total} = {priority_correct / total:.4f}")
    print(f"Both correct: {both_correct}/{total}")
    print(f"Wrong category IDs: {wrong_category_ids}")


if __name__ == "__main__":
    main()
