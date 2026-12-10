import pandas as pd

data = pd.read_csv("data/processed/expanded_features.csv")
original_data = pd.read_csv("data/processed/match_features.csv")

print("EXPANDED DATASET VALIDATION")
print("----------------------------")

print("Total rows:", len(data))
print("Unique matches:", data["match_id"].nunique())

print()
print("Rows by minute:")
print(data["minute"].value_counts().sort_index())

missing = data.isnull().sum().sum()

print()
print("Missing values:", missing)

duplicates = data.duplicated(
    subset=["match_id", "minute"]
).sum()

print("Duplicate observations:", duplicates)

missing_snapshots = 0
inconsistent_winners = 0

for match_id in data["match_id"].unique():

    match_data = data[data["match_id"] == match_id]

    minutes = sorted(match_data["minute"].tolist())

    if minutes != [5, 10, 15]:
        missing_snapshots += 1

    if match_data["blue_win"].nunique() != 1:
        inconsistent_winners += 1

print("Matches missing or with incorrect snapshots:", missing_snapshots)
print("Matches with inconsistent winners:", inconsistent_winners)

timestamp_difference = abs(
    data["timestamp"] - data["minute"] * 60000
)

print(
    "Largest timestamp difference:",
    timestamp_difference.max(),
    "milliseconds"
)

original_ids = set(original_data["match_id"])
expanded_ids = set(data["match_id"])

overlap = original_ids & expanded_ids

print("Overlap with original dataset:", len(overlap))

match_data = data[data["minute"] == 5]

blue_wins = len(match_data[match_data["blue_win"] == 1])
red_wins = len(match_data[match_data["blue_win"] == 0])

print()
print("Winners by team:")
print("Blue wins:", blue_wins)
print("Red wins:", red_wins)

print()
print("Feature Statistics:")

features = [
    "gold_diff",
    "xp_diff",
    "cs_diff",
    "jungle_cs_diff",
    "kill_diff",
    "tower_diff",
    "dragon_diff",
    "grub_diff",
    "first_blood",
    "first_tower",
    "first_dragon"
]

print(data[features].describe().round(2).to_string())

print()
print("Validation finished.")