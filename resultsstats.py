
import csv
import json
import os
import glob

INPUT_CSV = "output.csv"
RESULTS_DIR = "results"
OUTPUT_DIR = os.path.join(RESULTS_DIR, "matched_csv")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# load csv
def load_original_messages(filename):

    messages = {}

    with open(filename, "r", encoding="utf-8", newline="") as file:

        reader = csv.DictReader(file)

        for row in reader:

            comment_id = str(row["comment_id"])

            messages[comment_id] = row

    return messages

# match results to csv for easy comparing of text
def match_results(results_file, original_messages):

    with open(results_file, "r", encoding="utf-8") as file:
        results = json.load(file)

    matched_messages = []
    missing = 0

    for result in results:

        msg_id = str(result["msg_id"])

        if msg_id not in original_messages:

            missing += 1
            continue

        # retrieve original
        original = original_messages[msg_id].copy()

        # add result
        original["automod_is_permitted"] = result["is_permitted"]

        matched_messages.append(original)

    return matched_messages, missing

# percent permitted
def calculate_allowed_percentage(messages):

    if not messages:
        return 0.0

    allowed = sum(
        str(message["automod_is_permitted"]).lower() == "true"
        for message in messages
    )

    return (allowed / len(messages)) * 100

def save_csv(messages, output_file):

    if not messages:
        print(f"No matching messages for {output_file}")
        return

    fieldnames = list(messages[0].keys())

    with open(output_file, "w", encoding="utf-8", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(messages)

    print(f"Created: {output_file}")


def main():

    print("Loading original CSV...")

    original_messages = load_original_messages(INPUT_CSV)

    print(f"Loaded {len(original_messages)} original messages.")

    # find every results file
    results_files = glob.glob(
        os.path.join(RESULTS_DIR, "*_results.json")
    )

    if not results_files:

        print("No results JSON files found!")
        return

    print(f"Found {len(results_files)} results files.")

    for results_file in results_files:

        filter_name = os.path.basename(
            results_file
        ).replace("_results.json", "")

        print(f"\nProcessing: {filter_name}")

        matched, missing = match_results(
            results_file,
            original_messages
        )

        output_file = os.path.join(
            OUTPUT_DIR,
            f"{filter_name}.csv"
        )

        save_csv(matched, output_file)

        percentage = calculate_allowed_percentage(matched)

        print(f"Matched messages: {len(matched)}")
        print(f"Unmatched messages: {missing}")
        print(f"Allowed messages: {percentage:.2f}%")

    print("\nAll CSV files created!")


if __name__ == "__main__":
    main()
