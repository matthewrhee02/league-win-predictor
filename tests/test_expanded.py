import unittest
import json
import pandas as pd


class TestExpandedData(unittest.TestCase):

    def setUp(self):

        self.data = pd.read_csv(
            "data/processed/expanded_features.csv"
        )

        self.original_data = pd.read_csv(
            "data/processed/match_features.csv"
        )

        with open("splits/expanded_split.json", "r") as file:
            self.splits = json.load(file)


    def test_dataset_size(self):

        total_rows = len(self.data)
        total_matches = self.data["match_id"].nunique()

        self.assertEqual(total_rows, 3000)
        self.assertEqual(total_matches, 1000)


    def test_missing_values(self):

        missing = self.data.isnull().sum().sum()

        self.assertEqual(missing, 0)


    def test_duplicate_observations(self):

        duplicates = self.data.duplicated(
            subset=["match_id", "minute"]
        ).sum()

        self.assertEqual(duplicates, 0)


    def test_snapshots(self):

        for match_id in self.data["match_id"].unique():

            match_data = self.data[
                self.data["match_id"] == match_id
            ]

            minutes = sorted(
                match_data["minute"].tolist()
            )

            self.assertEqual(minutes, [5, 10, 15])


    def test_timestamps(self):

        differences = abs(
            self.data["timestamp"]
            - self.data["minute"] * 60000
        )

        self.assertTrue((differences <= 30000).all())


    def test_features(self):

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

        for feature in features:

            self.assertIn(feature, self.data.columns)

            self.assertTrue(
                pd.api.types.is_numeric_dtype(
                    self.data[feature]
                )
            )


    def test_target_variable(self):

        winners = set(self.data["blue_win"].unique())

        self.assertEqual(winners, {0, 1})


    def test_match_outcomes(self):

        for match_id in self.data["match_id"].unique():

            match_data = self.data[
                self.data["match_id"] == match_id
            ]

            winners = match_data["blue_win"].nunique()

            self.assertEqual(winners, 1)


    def test_dataset_overlap(self):

        original_ids = set(
            self.original_data["match_id"]
        )

        expanded_ids = set(
            self.data["match_id"]
        )

        overlap = original_ids & expanded_ids

        self.assertEqual(len(overlap), 0)


    def test_dataset_splits(self):

        train_ids = set(self.splits["train"])
        val_ids = set(self.splits["validation"])
        test_ids = set(self.splits["test"])

        self.assertEqual(len(self.splits["train"]), 700)
        self.assertEqual(len(self.splits["validation"]), 150)
        self.assertEqual(len(self.splits["test"]), 150)

        self.assertEqual(len(train_ids), 700)
        self.assertEqual(len(val_ids), 150)
        self.assertEqual(len(test_ids), 150)

        self.assertEqual(len(train_ids & val_ids), 0)
        self.assertEqual(len(train_ids & test_ids), 0)
        self.assertEqual(len(val_ids & test_ids), 0)

        all_ids = train_ids | val_ids | test_ids

        dataset_ids = set(
            self.data["match_id"].unique()
        )

        self.assertEqual(all_ids, dataset_ids)


if __name__ == "__main__":

    unittest.main()