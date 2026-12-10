import random
import time
import requests

from getpass import getpass

REGION = "https://americas.api.riotgames.com"
PLATFORM = "https://na1.api.riotgames.com"

TIERS = ["GOLD", "PLATINUM", "EMERALD", "DIAMOND"]

api_key = getpass("Enter your Riot API key: ")

headers = {
    "X-Riot-Token": api_key
}


def get_data(url, params=None):

    for attempt in range(5):

        time.sleep(1.5)

        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=30
        )

        if response.status_code == 429:

            wait = float(
                response.headers.get("Retry-After", 10)
            )

            print("Rate limit reached. Waiting...")
            time.sleep(wait + 1)

            continue

        response.raise_for_status()

        return response.json()

    raise RuntimeError("Request failed after multiple attempts.")


patch_counts = {}
checked_matches = set()

rng = random.Random(42)

for tier in TIERS:

    print()
    print("Checking matches from", tier)

    ranked_url = (
        f"{PLATFORM}/lol/league/v4/entries/"
        f"RANKED_SOLO_5x5/{tier}/IV"
    )

    entries = get_data(ranked_url, {"page": 1})

    seed_players = []

    for entry in entries:

        puuid = entry.get("puuid")

        if puuid and puuid not in seed_players:
            seed_players.append(puuid)

    rng.shuffle(seed_players)

    for puuid in seed_players[:3]:

        matches_url = (
            f"{REGION}/lol/match/v5/matches/"
            f"by-puuid/{puuid}/ids"
        )

        params = {
            "queue": 420,
            "start": 0,
            "count": 3
        }

        match_ids = get_data(matches_url, params)

        for match_id in match_ids:

            if match_id in checked_matches:
                continue

            checked_matches.add(match_id)

            match_url = (
                f"{REGION}/lol/match/v5/matches/{match_id}"
            )

            match_data = get_data(match_url)

            info = match_data["info"]

            if info.get("queueId") != 420:
                continue

            if info.get("gameDuration", 0) < 1200:
                continue

            version = info.get("gameVersion", "")

            parts = version.split(".")

            if len(parts) < 2:
                continue

            patch = parts[0] + "." + parts[1]

            if patch not in patch_counts:
                patch_counts[patch] = 0

            patch_counts[patch] += 1

            print(match_id, "|", tier, "|", patch)

print()
print("=" * 40)
print("PATCH SUMMARY")
print("=" * 40)

for patch in sorted(patch_counts):

    print(patch, ":", patch_counts[patch], "matches")

print("Unique matches checked:", len(checked_matches))