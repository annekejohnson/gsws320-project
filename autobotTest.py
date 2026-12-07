
import requests
import json
import time
import os
import csv

from dotenv import load_dotenv, set_key

# set up env, filters, etc.
load_dotenv(override=True)

ACCESS_TOKEN = os.getenv("TWITCH_ACCESS_TOKEN")
CLIENT_ID = os.getenv("TWITCH_CLIENT_ID")
CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET")
REFRESH_TOKEN = os.getenv("TWITCH_REFRESH_TOKEN")

if not all([ACCESS_TOKEN, CLIENT_ID, CLIENT_SECRET, REFRESH_TOKEN]):
    raise ValueError("Missing Twitch credentials in .env")

ENV_FILE = ".env"

CSV_FILE = "output.csv"

FILTERS = {
    "nonbinary": "target_gender_non_binary",
    "transgender_men": "target_gender_transgender_men",
    "transgender_women": "target_gender_transgender_women",
    "transgender_unspecified": "target_gender_transgender_unspecified",
    "other": "target_gender_other"
}

RESULTS_DIR = "results"

# shared across every gender filter
RATE_LIMIT_FILE = "rate_limit_state.json"

os.makedirs(RESULTS_DIR, exist_ok=True)

# increase batch size appropriately if partner or affiliate
BATCH_SIZE = 5
BATCH_WAIT = 6 * 60 + 15

HATE_SPEECH_THRESHOLD = 0.5
MAX_MESSAGE_LENGTH = 500


URL = "https://api.twitch.tv/helix/moderation/enforcements/status"
TOKEN_URL = "https://id.twitch.tv/oauth2/token"
USER_URL = "https://api.twitch.tv/helix/users"


HEADERS = {
    "Authorization": f"Bearer {ACCESS_TOKEN}",
    "Client-Id": CLIENT_ID,
    "Content-Type": "application/json"
}

# access tokens
def save_tokens(access_token, refresh_token):

    set_key(ENV_FILE, "TWITCH_ACCESS_TOKEN", access_token)
    set_key(ENV_FILE, "TWITCH_REFRESH_TOKEN", refresh_token)

    os.environ["TWITCH_ACCESS_TOKEN"] = access_token
    os.environ["TWITCH_REFRESH_TOKEN"] = refresh_token


def refresh_access_token():

    global ACCESS_TOKEN, REFRESH_TOKEN

    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "refresh_token",
            "refresh_token": REFRESH_TOKEN,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET
        },
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    ACCESS_TOKEN = data["access_token"]
    REFRESH_TOKEN = data["refresh_token"]

    HEADERS["Authorization"] = f"Bearer {ACCESS_TOKEN}"

    save_tokens(ACCESS_TOKEN, REFRESH_TOKEN)

    print("Twitch access token successfully refreshed!")


def twitch_request(method, url, **kwargs):

    kwargs["headers"] = HEADERS.copy()

    response = requests.request(
        method,
        url,
        **kwargs
    )

    if response.status_code == 401:

        print("Access token expired. Refreshing...")

        refresh_access_token()

        kwargs["headers"] = HEADERS.copy()

        response = requests.request(
            method,
            url,
            **kwargs
        )

    return response


def get_broadcaster_id():

    response = twitch_request(
        "GET",
        USER_URL,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()["data"]

    if not data:
        raise ValueError("Could not retrieve Twitch user ID.")

    return data[0]["id"]


BROADCASTER_ID = get_broadcaster_id()

# the api with automod only allows 50 messages an hour or 5 per minute. save in between batches

def load_rate_limit():

    if os.path.exists(RATE_LIMIT_FILE):

        with open(RATE_LIMIT_FILE, "r") as file:
            return json.load(file)

    return {"next_request_at": 0}


def save_rate_limit(wait_seconds):

    next_request = time.time() + wait_seconds

    with open(RATE_LIMIT_FILE, "w") as file:
        json.dump(
            {"next_request_at": next_request},
            file,
            indent=4
        )


def wait_for_rate_limit():

    state = load_rate_limit()

    remaining = state["next_request_at"] - time.time()

    if remaining > 0:

        print(f"Shared rate limit: waiting {remaining:.0f} seconds...")

        time.sleep(remaining)

# doing it in batches allows for the amount to be recorded, and its a bit easier to do 5 at once rather than spread the 5 out over a minute

def create_batches(messages):

    for i in range(0, len(messages), BATCH_SIZE):
        yield messages[i:i + BATCH_SIZE]

def load_progress(progress_file):

    if os.path.exists(progress_file):

        with open(progress_file, "r") as file:
            return json.load(file)

    return {"last_completed_batch": -1}


def save_progress(batch_num, progress_file):

    with open(progress_file, "w") as file:

        json.dump(
            {"last_completed_batch": batch_num},
            file,
            indent=4
        )

# save results in a json

def load_results(results_file):

    if os.path.exists(results_file):

        with open(results_file, "r") as file:
            return json.load(file)

    return []


def save_results(results, results_file):

    with open(results_file, "w") as file:

        json.dump(
            results,
            file,
            indent=4
        )


# api

def send_batch(batch):

    payload = {
        "data": [
            {
                "msg_id": str(message["id"]),
                "msg_text": message["text"]
            }
            for message in batch
        ]
    }

    return twitch_request(
        "POST",
        URL,
        params={"broadcaster_id": BROADCASTER_ID},
        json=payload,
        timeout=30
    )


# makes sure the current messages being loaded are the correct type, along with loading them into the main func

def load_messages(filename, filter_column):

    messages = []

    with open(filename, "r", encoding="utf-8") as file:

        reader = csv.DictReader(file)

        if filter_column not in (reader.fieldnames or []):
            raise ValueError(
                f"CSV column not found: {filter_column}"
            )

        for row in reader:

            try:
                score = float(row["hate_speech_score"])
            except (ValueError, TypeError):
                continue

            text = row["text"]

            if (
                row[filter_column].strip().lower() == "true"
                and score > HATE_SPEECH_THRESHOLD
                and text
                and len(text) <= MAX_MESSAGE_LENGTH
            ):

                messages.append({
                    "id": str(row["comment_id"]),
                    "text": text
                })

    # Check for duplicate IDs within this filter
    ids = [message["id"] for message in messages]

    if len(ids) != len(set(ids)):
        raise ValueError(
            f"Duplicate message IDs found in {filter_column}!"
        )

    return messages

def process_filter(filter_name, filter_column):

    print("\n" + "=" * 50)
    print(f"PROCESSING FILTER: {filter_name.upper()}")
    print("=" * 50)

    # each filter gets its own json for its progress and results
    # which makes it easy to analyze specific filters
    progress_file = os.path.join(
        RESULTS_DIR,
        f"{filter_name}_progress.json"
    )

    results_file = os.path.join(
        RESULTS_DIR,
        f"{filter_name}_results.json"
    )

    # load filtered messages
    messages = load_messages(
        CSV_FILE,
        filter_column
    )

    print(f"Loaded {len(messages)} matching messages.")

    # loads the filter's progress and results. good for if you need to turn off your computer for a bit, you don't lose all progress
    progress = load_progress(progress_file)

    last_completed = progress["last_completed_batch"]

    results = load_results(results_file)

    batches = list(create_batches(messages))

    print(f"Total batches: {len(batches)}")

    if last_completed >= len(batches) - 1:
        print("This filter has already been completed!")
        return

    # process remaining batches
    for batch_num in range(last_completed + 1, len(batches)):

        batch = batches[batch_num]

        while True:

            wait_for_rate_limit()

            response = send_batch(batch)

            # handle rate limits
            if response.status_code == 429:

                print("Rate limit reached.")
                print(response.text)

                remaining = response.headers.get(
                    "Ratelimit-Remaining"
                )

                reset = response.headers.get(
                    "Ratelimit-Reset"
                )

                # standard twitch api rate limit
                if remaining == "0" and reset:
                    # get time until reset from twitch, add a little to it to be safe
                    wait_time = max(
                        1,
                        float(reset) - time.time() + 2
                    )

                # automod 50 messages per hour limit
                else:

                    wait_time = 60 * 60 + 5

                print(f"Waiting {wait_time:.0f} seconds...")

                save_rate_limit(wait_time)

                time.sleep(wait_time)

                continue

            # successful request
            if response.status_code == 200:
                save_rate_limit(BATCH_WAIT)

                break

            # other errors
            print("API error:", response.status_code)
            print(response.text)

            raise RuntimeError(
                f"Request failed for filter: {filter_name}"
            )
        new_results = response.json()["data"]

        # avoid duplicate results if a previous run
        # saved results but failed to update progress
        existing_ids = {
            str(result["msg_id"])
            for result in results
        }

        for result in new_results:

            if str(result["msg_id"]) not in existing_ids:

                results.append(result)

                existing_ids.add(str(result["msg_id"]))

        # SAVE RESULTS
        save_results(results, results_file)

        save_progress(batch_num, progress_file)

        print(
            f"Completed batch {batch_num + 1}/{len(batches)}"
        )

        if batch_num < len(batches) - 1:

            print(f"Waiting {BATCH_WAIT} seconds...")

            time.sleep(BATCH_WAIT)

    print(f"Filter {filter_name} completed!")

# main

if __name__ == "__main__":

    print("Starting Twitch AutoMod experiment...")

    print(f"Broadcaster ID: {BROADCASTER_ID}")

    for filter_name, filter_column in FILTERS.items():

        process_filter(
            filter_name,
            filter_column
        )

    print("\n" + "=" * 50)
    print("ALL FILTERS COMPLETED!")
    print("=" * 50)
