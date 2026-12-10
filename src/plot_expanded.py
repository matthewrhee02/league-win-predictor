import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path

data = pd.read_csv("results/expanded_results.csv")

comparisons = pd.read_csv(
    "results/expanded_comparisons.csv"
)

folder = Path("figures")
folder.mkdir(parents=True, exist_ok=True)

models = [
    "Majority Baseline",
    "Gold Baseline",
    "Gold-only Logistic Regression",
    "Full Logistic Regression",
    "Random Forest",
    "XGBoost"
]

minutes = [5, 10, 15]


# Graph 1: Expanded test accuracy

large_data = data[
    data["experiment"] == "Large newer-patch"
]

plt.figure(figsize=(10, 6))

for model in models:

    model_data = large_data[
        large_data["model"] == model
    ]

    model_data = model_data.sort_values("minute")

    plt.plot(
        model_data["minute"],
        model_data["accuracy"],
        marker="o",
        label=model
    )

plt.title("Final Test Accuracy on Expanded Dataset")
plt.xlabel("Minutes into Game")
plt.ylabel("Accuracy (%)")
plt.xticks(minutes)
plt.ylim(40, 100)
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    folder / "expanded_test_accuracy.png",
    dpi=300
)

plt.close()


# Graph 2: Training dataset size comparison

small_data = data[
    data["experiment"] == "Small newer-patch"
]

ml_models = models[2:]

plt.figure(figsize=(10, 6))

for model in ml_models:

    small_model = small_data[
        small_data["model"] == model
    ].sort_values("minute")

    large_model = large_data[
        large_data["model"] == model
    ].sort_values("minute")

    difference = (
        large_model["accuracy"].to_numpy()
        - small_model["accuracy"].to_numpy()
    )

    plt.plot(
        minutes,
        difference,
        marker="o",
        label=model
    )

plt.axhline(0, color="black", linestyle="--")

plt.title("Effect of Increasing Training Data from 255 to 850 Matches")
plt.xlabel("Minutes into Game")
plt.ylabel("Accuracy Difference (Percentage Points)")
plt.xticks(minutes)
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    folder / "training_size_comparison.png",
    dpi=300
)

plt.close()


# Graph 3: Cross-patch comparison at 15 minutes

cross_data = data[
    data["experiment"] == "Cross-patch"
]

cross_accuracy = []
small_accuracy = []
large_accuracy = []

for model in ml_models:

    cross_model = cross_data[
        (cross_data["model"] == model) &
        (cross_data["minute"] == 15)
    ]

    small_model = small_data[
        (small_data["model"] == model) &
        (small_data["minute"] == 15)
    ]

    large_model = large_data[
        (large_data["model"] == model) &
        (large_data["minute"] == 15)
    ]

    cross_accuracy.append(
        cross_model["accuracy"].iloc[0]
    )

    small_accuracy.append(
        small_model["accuracy"].iloc[0]
    )

    large_accuracy.append(
        large_model["accuracy"].iloc[0]
    )

positions = np.arange(len(ml_models))
width = 0.25

plt.figure(figsize=(11, 6))

plt.bar(
    positions - width,
    cross_accuracy,
    width,
    label="Cross-patch (255)"
)

plt.bar(
    positions,
    small_accuracy,
    width,
    label="Newer-patch (255)"
)

plt.bar(
    positions + width,
    large_accuracy,
    width,
    label="Newer-patch (850)"
)

labels = [
    "Gold-only Logistic",
    "Full Logistic",
    "Random Forest",
    "XGBoost"
]

plt.title("Cross-patch and Training Size Comparison at 15 Minutes")
plt.xlabel("Model")
plt.ylabel("Accuracy (%)")
plt.xticks(positions, labels)
plt.ylim(0, 100)
plt.legend()
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

plt.savefig(
    folder / "cross_patch_comparison.png",
    dpi=300
)

plt.close()


# Graph 4: Confidence intervals from 5 to 15 minutes

time_data = comparisons[
    comparisons["comparison"].str.contains(
        "15 vs 5 minutes"
    )
]

differences = time_data["difference"]

lower_errors = differences - time_data["ci_lower"]
upper_errors = time_data["ci_upper"] - differences

labels = []

for name in time_data["comparison"]:

    name = name.replace(": 15 vs 5 minutes", "")
    labels.append(name)

plt.figure(figsize=(11, 6))

plt.errorbar(
    differences,
    labels,
    xerr=[lower_errors, upper_errors],
    fmt="o",
    capsize=5
)

plt.axvline(0, color="black", linestyle="--")

plt.title("Accuracy Improvement from 5 to 15 Minutes")
plt.xlabel("Accuracy Difference (Percentage Points)")
plt.ylabel("Model")
plt.grid(axis="x", alpha=0.3)
plt.tight_layout()

plt.savefig(
    folder / "expanded_confidence_intervals.png",
    dpi=300
)

plt.close()

print("All expanded visualizations saved.")