import json
import random
import numpy as np
import pandas as pd

from pathlib import Path
from math import sqrt

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, roc_auc_score, log_loss, brier_score_loss
from xgboost import XGBClassifier

original_data = pd.read_csv("data/processed/match_features.csv")
expanded_data = pd.read_csv("data/processed/expanded_features.csv")

with open("splits/match_split.json", "r") as file:
    original_splits = json.load(file)

with open("splits/expanded_split.json", "r") as file:
    expanded_splits = json.load(file)

original_train_ids = (
    original_splits["train"] + original_splits["validation"]
)

expanded_train_ids = (
    expanded_splits["train"] + expanded_splits["validation"]
)

expanded_test_ids = expanded_splits["test"]

rng = random.Random(42)

small_train_ids = rng.sample(expanded_train_ids, 255)

assert len(set(original_train_ids)) == 255
assert len(set(expanded_train_ids)) == 850
assert len(set(expanded_test_ids)) == 150

assert not set(original_train_ids) & set(expanded_test_ids)
assert not set(expanded_train_ids) & set(expanded_test_ids)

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

results = []
prediction_rows = []


def confidence_interval(actual, predictions):

    total = len(actual)

    correct = np.sum(
        np.array(actual) == np.array(predictions)
    )

    accuracy = correct / total

    z = 1.96

    denominator = 1 + z ** 2 / total

    center = (
        accuracy + z ** 2 / (2 * total)
    ) / denominator

    margin = (
        z * sqrt(
            accuracy * (1 - accuracy) / total
            + z ** 2 / (4 * total ** 2)
        )
    ) / denominator

    lower = (center - margin) * 100
    upper = (center + margin) * 100

    return lower, upper


def show_results(experiment, minute, name, test_data,
                 predictions, probabilities=None):

    actual = test_data["blue_win"]

    accuracy = accuracy_score(actual, predictions) * 100

    lower, upper = confidence_interval(actual, predictions)

    correct = np.sum(
        np.array(actual) == np.array(predictions)
    )

    auc = None
    loss = None
    brier = None

    print()
    print(name)
    print("Accuracy:", round(accuracy, 2), "%")
    print("Correct games:", correct, "/", len(actual))
    print("95% CI:", round(lower, 2), "to", round(upper, 2))

    if probabilities is not None:

        loss = log_loss(actual, probabilities, labels=[0, 1])
        brier = brier_score_loss(actual, probabilities)

        print("Log Loss:", round(loss, 4))
        print("Brier Score:", round(brier, 4))

        if actual.nunique() == 2:

            auc = roc_auc_score(actual, probabilities)

            print("ROC-AUC:", round(auc, 4))

    results.append({
        "experiment": experiment,
        "minute": minute,
        "model": name,
        "accuracy": accuracy,
        "correct": correct,
        "ci_lower": lower,
        "ci_upper": upper,
        "roc_auc": auc,
        "log_loss": loss,
        "brier_score": brier
    })

    for match_id, winner, prediction in zip(
        test_data["match_id"], actual, predictions
    ):

        prediction_rows.append({
            "experiment": experiment,
            "minute": minute,
            "model": name,
            "match_id": match_id,
            "actual": int(winner),
            "prediction": int(prediction),
            "correct": int(winner == prediction)
        })


def run_experiment(experiment, data, train_ids):

    print()
    print("=" * 50)
    print(experiment)
    print("=" * 50)

    for minute in [5, 10, 15]:

        print()
        print("-" * 40)
        print("MINUTE:", minute)
        print("-" * 40)

        minute_data = data[data["minute"] == minute]

        train_data = minute_data[
            minute_data["match_id"].isin(train_ids)
        ]

        test_data = expanded_data[
            (expanded_data["minute"] == minute) &
            (expanded_data["match_id"].isin(expanded_test_ids))
        ]

        assert len(train_data) == len(train_ids)
        assert len(test_data) == 150
        assert train_data["match_id"].is_unique
        assert test_data["match_id"].is_unique

        X_train = train_data[features]
        y_train = train_data["blue_win"]

        X_test = test_data[features]
        y_test = test_data["blue_win"]

        print("Training matches:", len(train_data))
        print("Test matches:", len(test_data))

        if y_train.mean() >= 0.5:
            majority_prediction = 1
        else:
            majority_prediction = 0

        majority_predictions = np.full(
            len(y_test), majority_prediction
        )

        show_results(
            experiment, minute, "Majority Baseline",
            test_data, majority_predictions
        )

        gold_predictions = []

        for gold in test_data["gold_diff"]:

            if gold > 0:
                gold_predictions.append(1)
            elif gold < 0:
                gold_predictions.append(0)
            else:
                gold_predictions.append(majority_prediction)

        show_results(
            experiment, minute, "Gold Baseline",
            test_data, gold_predictions
        )

        gold_features = ["gold_diff"]

        gold_scaler = StandardScaler()

        X_train_gold = gold_scaler.fit_transform(
            train_data[gold_features]
        )

        X_test_gold = gold_scaler.transform(
            test_data[gold_features]
        )

        gold_model = LogisticRegression(max_iter=1000)

        gold_model.fit(X_train_gold, y_train)

        predictions = gold_model.predict(X_test_gold)
        probabilities = gold_model.predict_proba(X_test_gold)[:, 1]

        show_results(
            experiment, minute, "Gold-only Logistic Regression",
            test_data, predictions, probabilities
        )

        scaler = StandardScaler()

        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        logistic_model = LogisticRegression(max_iter=1000)

        logistic_model.fit(X_train_scaled, y_train)

        predictions = logistic_model.predict(X_test_scaled)
        probabilities = logistic_model.predict_proba(X_test_scaled)[:, 1]

        show_results(
            experiment, minute, "Full Logistic Regression",
            test_data, predictions, probabilities
        )

        forest_model = RandomForestClassifier(
            n_estimators=100,
            max_depth=5,
            min_samples_leaf=3,
            random_state=42
        )

        forest_model.fit(X_train, y_train)

        predictions = forest_model.predict(X_test)
        probabilities = forest_model.predict_proba(X_test)[:, 1]

        show_results(
            experiment, minute, "Random Forest",
            test_data, predictions, probabilities
        )

        xgboost_model = XGBClassifier(
            n_estimators=100,
            max_depth=3,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            objective="binary:logistic",
            eval_metric="logloss",
            random_state=42
        )

        xgboost_model.fit(X_train, y_train)

        predictions = xgboost_model.predict(X_test)
        probabilities = xgboost_model.predict_proba(X_test)[:, 1]

        show_results(
            experiment, minute, "XGBoost",
            test_data, predictions, probabilities
        )


run_experiment(
    "Cross-patch",
    original_data,
    original_train_ids
)

run_experiment(
    "Small newer-patch",
    expanded_data,
    small_train_ids
)

run_experiment(
    "Large newer-patch",
    expanded_data,
    expanded_train_ids
)

folder = Path("results")
folder.mkdir(parents=True, exist_ok=True)

results_data = pd.DataFrame(results)
results_data.to_csv(
    folder / "expanded_results.csv", index=False
)

predictions_data = pd.DataFrame(prediction_rows)
predictions_data.to_csv(
    folder / "expanded_predictions.csv", index=False
)

print()
print("=" * 50)
print("ALL EXPERIMENTS FINISHED")
print("=" * 50)

print("Results saved to results/expanded_results.csv")
print("Predictions saved to results/expanded_predictions.csv")