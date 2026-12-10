import json
import numpy as np
import pandas as pd

data = pd.read_csv("results/expanded_predictions.csv")

with open("splits/expanded_split.json", "r") as file:
    splits = json.load(file)

test_ids = splits["test"]

models = [
    "Gold-only Logistic Regression",
    "Full Logistic Regression",
    "Random Forest",
    "XGBoost"
]

rng = np.random.default_rng(42)

samples = rng.integers(
    0,
    len(test_ids),
    size=(5000, len(test_ids))
)

results = []


def get_predictions(experiment, minute, model):

    selected_data = data[
        (data["experiment"] == experiment) &
        (data["minute"] == minute) &
        (data["model"] == model)
    ]

    assert selected_data["match_id"].is_unique
    assert set(selected_data["match_id"]) == set(test_ids)

    selected_data = selected_data.set_index("match_id")
    selected_data = selected_data.loc[test_ids]

    return selected_data


def compare(name, experiment1, minute1, model1,
            experiment2, minute2, model2):

    data1 = get_predictions(
        experiment1, minute1, model1
    )

    data2 = get_predictions(
        experiment2, minute2, model2
    )

    assert np.array_equal(
        data1["actual"].to_numpy(),
        data2["actual"].to_numpy()
    )

    correct1 = data1["correct"].to_numpy()
    correct2 = data2["correct"].to_numpy()

    accuracy1 = correct1.mean() * 100
    accuracy2 = correct2.mean() * 100

    difference = accuracy1 - accuracy2

    bootstrap1 = correct1[samples].mean(axis=1) * 100
    bootstrap2 = correct2[samples].mean(axis=1) * 100

    differences = bootstrap1 - bootstrap2

    lower = np.percentile(differences, 2.5)
    upper = np.percentile(differences, 97.5)

    print()
    print(name)
    print("Accuracy difference:", round(difference, 2))
    print("95% CI:", round(lower, 2), "to", round(upper, 2))

    results.append({
        "comparison": name,
        "difference": difference,
        "ci_lower": lower,
        "ci_upper": upper
    })


print("=" * 50)
print("EFFECT OF TRAINING DATA SIZE")
print("=" * 50)

for minute in [5, 10, 15]:

    for model in models:

        name = model + " at " + str(minute) + " minutes"

        compare(
            name,
            "Large newer-patch", minute, model,
            "Small newer-patch", minute, model
        )


print()
print("=" * 50)
print("NEWER PATCH VS CROSS-PATCH")
print("=" * 50)

for minute in [5, 10, 15]:

    for model in models:

        name = model + " at " + str(minute) + " minutes"

        compare(
            "Newer vs cross-patch: " + name,
            "Small newer-patch", minute, model,
            "Cross-patch", minute, model
        )


print()
print("=" * 50)
print("IMPROVEMENT FROM 5 TO 15 MINUTES")
print("=" * 50)

for model in models + ["Gold Baseline"]:

    compare(
        model + ": 15 vs 5 minutes",
        "Large newer-patch", 15, model,
        "Large newer-patch", 5, model
    )


print()
print("=" * 50)
print("COMPLEX MODELS VS GOLD-ONLY MODEL")
print("=" * 50)

for model in models[1:]:

    compare(
        model + " vs Gold-only at 15 minutes",
        "Large newer-patch", 15, model,
        "Large newer-patch", 15,
        "Gold-only Logistic Regression"
    )


results_data = pd.DataFrame(results)

results_data.to_csv(
    "results/expanded_comparisons.csv",
    index=False
)

print()
print("Comparisons saved to results/expanded_comparisons.csv")