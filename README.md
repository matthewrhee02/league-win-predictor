# league-win-predictor

**When Is a League of Legends Game Decided?**

Predicting Match Outcomes from Early Game Data

**Author:** Matthew Rhee  
**Course:** CS506 – Data Science

**Presentation:** [YouTube Video](https://youtu.be/GQzIKaquV8A)

## Build and Run Instructions

The processed datasets and saved match splits are included in this repository. This allows the modeling experiments to be reproduced without collecting new matches from the Riot Games API or using an API key.

The project was developed using Python 3.14 on an Apple Silicon Mac. To run the project, you will need Python 3.14 (available as `python3`), Git, and Make. On macOS, Homebrew is also needed so that the Makefile can install `libomp` for XGBoost if it is not already installed.

Clone the repository:

```bash
git clone https://github.com/matthewrhee02/league-win-predictor.git
cd league-win-predictor
```

Install all required Python packages and build the project:

```bash
make build
```

This creates a virtual environment, installs the dependencies from `requirements.txt`, and compiles the Python scripts in `src` to check for syntax errors.

Run the entire project:

```bash
make
```

This runs the automated tests, validates both processed datasets, reproduces the original validation and final test results, runs the expanded experiments and paired bootstrap comparisons, and generates the visualizations. The Makefile uses the virtual environment directly, so it is not necessary to activate it manually.

The following commands can also be used individually after running `make build`:

| Command | Description |
|---|---|
| `make install` | Creates the virtual environment and installs dependencies |
| `make build` | Installs dependencies and compiles the Python scripts |
| `make test` | Runs all 18 automated tests |
| `make validate` | Validates the original and expanded processed datasets |
| `make models` | Reproduces the original validation model results |
| `make final` | Reproduces the original final test results |
| `make expanded` | Runs the expanded modeling experiments and paired bootstrap comparisons |
| `make plots` | Generates the static and interactive visualizations |
| `make` or `make all` | Builds and runs the project |

The additional original validation bootstrap comparisons can be reproduced by running:

```bash
.venv/bin/python src/confidence_intervals.py
.venv/bin/python src/compare_models.py
```

The expanded experiment results are saved in the `results` folder, and the visualizations are saved in the `figures` folder. To view the interactive graph on macOS, run:

```bash
open figures/interactive_gold.html
```

On other systems, the HTML file can be opened directly in a web browser. GitHub's normal file preview does not render the interactive graph.

### Automated Testing

I used Python's `unittest` library to create 18 automated tests. These tests check the size of each dataset, missing values, duplicate observations, the extracted features, the target variable, and whether each match contains all 3 snapshots. The expanded tests also check snapshot timestamps and whether any matches overlap between the two datasets. Both sets of tests verify that the training, validation, and testing groups are separate and contain all of the expected matches.

I also created a [GitHub Actions workflow](.github/workflows/tests.yml) that builds the project and runs the tests on Ubuntu whenever I push changes to the main branch or create a pull request to it.

### Raw Data Collection

The original raw match and timeline JSON files are not included in the repository. The collection, feature extraction, split creation, and raw data audit scripts are included, but these steps require the raw files or access to the Riot Games API where applicable. The default Makefile uses the saved processed datasets and splits instead. This also prevents the original datasets and splits from being changed during reproduction.

To collect new matches using the same method, a Riot API key can be obtained from the [Riot Games Developer Portal](https://developer.riotgames.com/). The collection scripts ask for the key using `getpass()` so that it is not displayed in the terminal or stored in the code. The patch filters are set to the versions used in this project. Since match histories change over time, running the collection scripts again is not guaranteed to return the exact same matches.

## Project Description

League of Legends is a competitive 5 vs 5 game where teams gain advantages through gold, experience, kills, objectives, towers, and other in game events. Although players often describe games as being won or lost early, it is not always clear how early the final result actually becomes predictable.

## Motivation

I chose this project because I regularly play League of Legends in my free time and wanted to understand the game through data instead of relying only on player intuition. I've noticed in my own games that I sometimes feel like we are winning in the early game but end up losing the match. A team could have more kills but less gold, more gold but fewer objectives, or an early advantage that disappears later in the game.

## Project Goals

The primary goal of this project is to predict the winner of a ranked League of Legends match using only information available at approximately 5, 10, and 15 minutes. The secondary goal is to investigate which early game features are most useful for predicting the winning team.

The project focuses on 4 main questions:

1. How accurately can the winner of a League of Legends match be predicted at 5, 10, and 15 minutes?
2. Which early game features are most strongly associated with winning?
3. Can models trained on one patch predict matches from a newer patch?
4. Does increasing the amount of training data improve the performance of the models?

The last 2 questions were added as I expanded the project after the November check-in.

## Data Collection

I collected the data using the official Riot Games API. I chose this data source because the API provides both the final result of each match and the timeline of in game statistics and events. This allows me to reconstruct the game state before the final result is known instead of using only end game statistics.

I used ranked players from Gold, Platinum, Emerald, and Diamond as seed players. I retrieved their PUUIDs using the League-V4 endpoint and used the Match-V5 endpoint to retrieve their Ranked Solo/Duo match IDs. For each eligible match, I downloaded the match information and the match timeline.

The collection process was:

Seed Players -> Retrieve PUUIDs -> Retrieve Ranked Match IDs -> Download Match Information -> Download Match Timelines

I tracked match IDs to avoid collecting duplicate matches and saved the raw data separately from the processed data. The collection scripts also include a delay between API requests and handle rate limits, connection failures, and temporary server errors. Missing match or timeline responses are skipped.

For the original experiment, I collected 312 matches and used the 300 matches from game version 16.20. After the November check-in, I collected 1,000 additional matches from game version 16.23. I used `check_current_patch.py` to check which game versions were available before selecting the newer patch. The expanded collection targeted 250 matches from seeds in each of the 4 ranks, requested recent matches, and excluded match IDs from the original dataset. It also saved collection information so that the program could be restarted without having to collect all of the matches again.

### Final Dataset

| Dataset | Game Version | Unique Matches | Observations | Blue Wins | Red Wins |
|---|---|---:|---:|---:|---:|
| Original | 16.20 | 300 | 900 | 148 | 152 |
| Expanded | 16.23 | 1,000 | 3,000 | 455 | 545 |
| Total | Both | 1,300 | 3,900 | 603 | 697 |

Both datasets contain North American Ranked Solo/Duo matches (queue ID 420). The ranks refer to the seed players used for collection and do not necessarily represent the rank of every player in a match.

Although I collected more matches than I had at the November check-in, the final collection is still smaller than the 5,000 to 10,000 matches originally proposed. I focused on completing the expanded experiments and validating both datasets instead of collecting more data without enough time to analyze it.

## Data Cleaning and Validation

Before extracting features, I restricted the data to Ranked Solo/Duo matches from the selected game version. I also removed duplicate matches, excluded matches shorter than 20 minutes, and skipped matches that did not have usable timeline data or frames within 30 seconds of all 3 requested timestamps. Removing short matches helped exclude remakes and other matches that would not provide usable 15 minute game states.

For each match, I selected the Riot timeline frame closest to each requested minute. I used the participant statistics from the selected frame and only counted events with timestamps at or before that frame. I then saved one row for each of the 3 snapshots in a CSV file.

I created validation and audit scripts to check the processed datasets against the original Riot timeline files. The results were:

| Validation Check | Original | Expanded |
|---|---:|---:|
| Missing values in processed data | 0 | 0 |
| Duplicate match-minute observations | 0 | 0 |
| Matches missing required snapshots | 0 | 0 |
| Numerical feature mismatches | 0 | 0 |
| First event feature mismatches | 0 | 0 |
| Events with timestamp 0 | 1,029 | 3,437 |
| Important gameplay events with timestamp 0 | 0 | 0 |
| Rows containing events after the exact requested minute | 12 | 18 |
| Maximum difference from requested minute | 420 ms | 376 ms |

There was no overlap between the original and expanded datasets. The expanded dataset also had no inconsistent winners across snapshots or missing event timestamps.

The events with a timestamp of 0 were item purchases, pause end events, skill level ups, and ward placements. None were champion kills, special champion kills, monster kills, or building kills used to calculate the event features.

Although the extraction code allows a maximum difference of 30 seconds, the actual selected frames were all within less than half a second of the requested minute. Some events occurred between the exact requested minute and the selected frame. Because of this, I describe the predictions as approximate 5, 10, and 15 minute predictions rather than exact minute predictions. All of the included events were recorded by the selected snapshot time.

The first event audits also showed that first blood was recorded by 5 minutes in all 300 original matches and 988 out of 1,000 expanded matches. First dragon was recorded by 15 minutes in all 300 original matches and 996 out of 1,000 expanded matches. These unusually consistent patterns agree with the raw timeline data, but they may reflect the sampled matches or the way the source data was recorded. The audits verify agreement with the API data, not the accuracy of the API itself.

## Feature Extraction

I extracted 11 features from each match snapshot. Most of the features are represented as the difference between the two teams so that the model can determine which team has an advantage and how large the advantage is.

For example:

```python
gold_diff = blue_gold - red_gold
```

- `gold_diff` - Difference in total team gold
- `xp_diff` - Difference in total team experience
- `cs_diff` - Difference in lane minions killed
- `jungle_cs_diff` - Difference in jungle minions killed
- `kill_diff` - Difference in credited champion kills
- `tower_diff` - Difference in towers destroyed
- `dragon_diff` - Difference in dragons taken
- `grub_diff` - Difference in Void Grubs taken
- `first_blood` - Team that earned first blood
- `first_tower` - Team that destroyed the first tower
- `first_dragon` - Team that killed the first dragon

All differences are calculated as Blue team values minus Red team values. The first event features use 1 if Blue earned the event, -1 if Red earned it, and 0 if the event had not occurred by the selected snapshot.

I chose these features because they represent different types of early game advantages. Gold and XP represent resources and progression, CS represents farming, and kills and objectives represent advantages gained through in game events.

The prediction target is `blue_win`, where 1 represents a Blue team win and 0 represents a Red team win. The match ID, minute, and timestamp are used to organize the data but are not used as model features. The final winner is used as the prediction target, not as an input feature.

## Model Evaluation

I divided the original and expanded datasets separately into training, validation, and testing groups. I sorted the matches by their start times and used a chronological 70/15/15 split so that the models would be evaluated on matches that occurred later than their development matches.

| Dataset | Training (70%) | Validation (15%) | Test (15%) |
|---|---:|---:|---:|
| Original | 210 | 45 | 45 |
| Expanded | 700 | 150 | 150 |

All 3 observations from the same match were kept in the same group. I saved the match IDs in `splits/match_split.json` and `splits/expanded_split.json` so that all models use the same groups each time the project is run.

During the original model development, I trained the models on 210 matches and compared them using 45 validation matches. After completing the model comparisons, I combined the training and validation sets to train the final models using 255 matches and evaluated them on the original 45 test matches.

For the expanded analysis, I kept the original experiment separate and performed 3 additional experiments:

| Experiment | Training Version | Training Matches | Test Version | Test Matches |
|---|---|---:|---|---:|
| A - Original | 16.20 | 255 | 16.20 | 45 |
| B - Cross-patch | 16.20 | 255 | 16.23 | 150 |
| C - Small newer-patch | 16.23 | 255 | 16.23 | 150 |
| D - Large newer-patch | 16.23 | 850 | 16.23 | 150 |

For Experiment C, I randomly selected 255 matches from the 850 newer-patch development matches using a random seed of 42. For Experiment D, I used all 850 training and validation matches. I did not use the expanded validation group for additional hyperparameter tuning because I wanted to keep the original model settings consistent.

Experiments B, C, and D all use the same 150 test matches. I compared Experiments B and C to see how well the models performed across patches using the same number of training matches. I compared Experiments C and D to see if using more training data improved the models. Both used the same patch, test matches, and model settings.

I trained separate models at 5, 10, and 15 minutes. Test matches were excluded from model fitting and the model settings were not changed based on final test performance. Some of my exploratory analysis and data checks used the full datasets, including test matches. I did not use these matches to train the models.

## Modeling Methods

I implemented 6 prediction methods:

- Majority Baseline - Predicts the team side that won more frequently in the training set. A tie defaults to Blue.
- Gold Baseline - Predicts the team with more gold at the selected minute. Ties use the majority baseline.
- Gold-only Logistic Regression - Uses only gold difference to predict the winning team.
- Full Logistic Regression - Uses all 11 extracted features to predict the winning team.
- Random Forest - Uses 100 decision trees with a maximum depth of 5 and a minimum of 3 samples per leaf.
- XGBoost - Uses 100 boosted trees with a maximum depth of 3, a learning rate of 0.05, and row and feature sampling rates of 0.8.

For both Logistic Regression models, I standardized the features using the training data and applied the same scaling to the evaluation data. Logistic Regression used a maximum of 1,000 iterations. Random Forest and XGBoost both used a random seed of 42. XGBoost used a binary logistic objective and log loss as its evaluation metric.

I started with the 2 baselines so that I could determine whether the more complicated models actually provided any additional information. I included gold-only Logistic Regression to separate the effect of using a machine learning model from the effect of adding more features. Random Forest and XGBoost can also capture more complicated relationships between the features than Logistic Regression.

### Evaluation Metrics

I evaluated the models using the following metrics:

- Accuracy: The percentage of matches where the model correctly predicted the winning team.
- ROC-AUC: Measures how well the model can distinguish between matches won by Blue and matches won by Red. A higher value is better.
- Log Loss: Measures the quality of predicted probabilities and penalizes incorrect predictions that are made with high confidence. A lower value is better.
- Brier Score: The average squared difference between the predicted probability and the actual outcome. A lower value is better.

Accuracy was used for all 6 prediction methods. ROC-AUC, log loss, and Brier score were used for the 4 machine learning models that produced probabilities.

I also calculated 95% Wilson confidence intervals for test accuracy and used 5000 paired bootstrap samples to estimate confidence intervals for accuracy differences. For the paired comparisons, I resampled the same match IDs for both models so that the comparison would not be affected by using different test matches. The differences are reported in percentage points.

## Exploratory Data Analysis

I first compared the gold differences of matches won by Blue and Red at each of the 3 timestamps.

| Winning Team | 5 Minutes | 10 Minutes | 15 Minutes |
|---|---:|---:|---:|
| Blue (median gold difference) | 264 | 718 | 1,734.5 |
| Red (median gold difference) | -293 | -1,073.5 | -1,815 |

![Gold Distribution](figures/gold_distribution.png)

The results suggest that teams that eventually win generally have larger gold advantages as the game progresses. There is still overlap between the distributions, which shows that having more gold does not guarantee a win.

## Original Experiment Results (Patch 16.20)

### Validation Results

The following results were obtained using the original 210 training matches and 45 validation matches.

| Model | 5 Minutes | 10 Minutes | 15 Minutes |
|---|---:|---:|---:|
| Majority Baseline | 40.00% | 40.00% | 40.00% |
| Gold Baseline | 60.00% | 66.67% | 75.56% |
| Gold-only Logistic Regression | 57.78% | 60.00% | 71.11% |
| Full Logistic Regression | 62.22% | 62.22% | 73.33% |
| Random Forest | 57.78% | 66.67% | 73.33% |
| XGBoost | 62.22% | 66.67% | 73.33% |

![Validation Accuracy Comparison](figures/accuracy_comparison.png)

The original validation graph shows 5 of the prediction methods. The table also includes the gold-only Logistic Regression results.

I used 5000 paired bootstrap samples to compare the validation accuracy of the gold baseline, full Logistic Regression, and Random Forest. All of the 95% confidence intervals for their accuracy differences included or touched 0. Because of this, I could not confidently conclude that one method performed better than the others on the validation set.

### Original Final Test Results (Experiment A)

After combining the training and validation groups, I evaluated the final models on 45 test matches.

| Model | 5 Minutes | 10 Minutes | 15 Minutes |
|---|---:|---:|---:|
| Majority Baseline | 51.11% | 51.11% | 51.11% |
| Gold Baseline | 62.22% | 66.67% | 77.78% |
| Gold-only Logistic Regression | 60.00% | 66.67% | 80.00% |
| Full Logistic Regression | 53.33% | 64.44% | 75.56% |
| Random Forest | 66.67% | 60.00% | 73.33% |
| XGBoost | 73.33% | 60.00% | 73.33% |

![Original Final Test Accuracy](figures/final_test_accuracy.png)

At 5 minutes, XGBoost achieved the highest accuracy of 73.33%. However, its log loss and Brier score were worse than those of the other machine learning models. At 15 minutes, gold-only Logistic Regression achieved the highest observed accuracy of 80.00% by correctly predicting 36 out of 45 matches.

The following table shows the additional evaluation metrics at 15 minutes.

| Model | ROC-AUC | Log Loss | Brier Score |
|---|---:|---:|---:|
| Gold-only Logistic Regression | 0.8538 | 0.4992 | 0.1636 |
| Full Logistic Regression | 0.7905 | 0.5558 | 0.1868 |
| Random Forest | 0.8063 | 0.5438 | 0.1822 |
| XGBoost | 0.7727 | 0.5648 | 0.1917 |

Gold-only Logistic Regression also achieved the highest ROC-AUC and lowest log loss and Brier score at 15 minutes. However, the original test set only contained 45 matches. The 95% Wilson confidence interval for its 80.00% accuracy was 66.18% to 89.10%, which is relatively wide. This was another reason why I wanted to evaluate more matches.

## Feature Importance

I used permutation importance on the original 45 validation matches to investigate which features were most useful for Random Forest predictions. I shuffled each feature 20 times and measured the average decrease in ROC-AUC. If shuffling a feature caused a large decrease in performance, that feature was considered more important to the model's predictions.

| Timestamp | Most Important | Second | Third |
|---|---|---|---|
| 5 Minutes | Gold Difference | CS Difference | Kill Difference |
| 10 Minutes | Gold Difference | Kill Difference | XP Difference |
| 15 Minutes | Gold Difference | XP Difference | CS Difference |

![5 Minute Feature Importance](figures/feature_importance_5.png)

![10 Minute Feature Importance](figures/feature_importance_10.png)

![15 Minute Feature Importance](figures/feature_importance_15.png)

Gold difference had the highest importance score at all 3 timestamps. Other features such as XP difference, kill difference, and CS difference also contributed to predictions. However, some of these features may contain similar information to gold difference. The results describe the trained Random Forest models on the original validation set and do not prove that gold is the cause of winning. I did not repeat permutation importance on the expanded dataset.

## Expanded Experiment Results (Patch 16.23)

### Cross-patch Results (Experiment B)

I first evaluated the models trained on the original 255 development matches using the 150 test matches from the newer patch. This allowed me to check whether the relationships learned from the original patch could still be used to predict newer matches.

| Model | 5 Minutes | 10 Minutes | 15 Minutes |
|---|---:|---:|---:|
| Majority Baseline | 61.33% | 61.33% | 61.33% |
| Gold Baseline | 56.67% | 67.33% | 75.33% |
| Gold-only Logistic Regression | 56.67% | 66.67% | 75.33% |
| Full Logistic Regression | 61.33% | 66.67% | 76.67% |
| Random Forest | 64.67% | 63.33% | 71.33% |
| XGBoost | 60.67% | 64.00% | 68.00% |

At 15 minutes, full Logistic Regression correctly predicted 115 out of 150 newer-patch matches even though it was trained using the older patch. All 4 machine learning models performed better than the majority baseline at 15 minutes. This suggests that the original models were still able to learn useful relationships that transferred to the newer patch.

### Small Newer-patch Results (Experiment C)

I then trained the same models using a random subset of 255 matches from the newer-patch development set.

| Model | 5 Minutes | 10 Minutes | 15 Minutes |
|---|---:|---:|---:|
| Majority Baseline | 61.33% | 61.33% | 61.33% |
| Gold Baseline | 56.67% | 67.33% | 75.33% |
| Gold-only Logistic Regression | 62.00% | 68.67% | 75.33% |
| Full Logistic Regression | 64.00% | 67.33% | 71.33% |
| Random Forest | 62.67% | 62.67% | 72.67% |
| XGBoost | 62.67% | 60.00% | 70.00% |

### Large Newer-patch Results (Experiment D)

Finally, I trained the same models using all 850 newer-patch development matches and evaluated them on the same 150 test matches.

| Model | 5 Minutes | 10 Minutes | 15 Minutes |
|---|---:|---:|---:|
| Majority Baseline | 61.33% | 61.33% | 61.33% |
| Gold Baseline | 56.67% | 67.33% | 75.33% |
| Gold-only Logistic Regression | 62.67% | 68.00% | 75.33% |
| Full Logistic Regression | 60.67% | 68.00% | 70.00% |
| Random Forest | 62.67% | 68.00% | 74.00% |
| XGBoost | 60.67% | 67.33% | 73.33% |

![Expanded Final Test Accuracy](figures/expanded_test_accuracy.png)

At 5 minutes, none of the models performed much better than the majority baseline. Gold-only Logistic Regression and Random Forest only predicted 2 more matches correctly than the majority baseline. At 10 minutes, gold-only Logistic Regression, full Logistic Regression, and Random Forest all achieved an accuracy of 68.00%.

At 15 minutes, the gold baseline and gold-only Logistic Regression both achieved an accuracy of 75.33% (113 out of 150 matches). Even after increasing the amount of training data, the more complicated models did not consistently perform better than the models using only gold difference.

The following table shows the additional evaluation metrics for Experiment D at 15 minutes.

| Model | ROC-AUC | Log Loss | Brier Score |
|---|---:|---:|---:|
| Gold-only Logistic Regression | 0.8293 | 0.5381 | 0.1760 |
| Full Logistic Regression | 0.8113 | 0.5521 | 0.1820 |
| Random Forest | 0.8135 | 0.5628 | 0.1857 |
| XGBoost | 0.8156 | 0.5483 | 0.1813 |

Just like the original experiment, gold-only Logistic Regression achieved the highest ROC-AUC and lowest log loss and Brier score at 15 minutes among the models in this experiment.

### Test Accuracy Confidence Intervals

| Model (15 Minutes) | Correct Predictions | Accuracy | 95% Wilson CI |
|---|---:|---:|---:|
| Majority Baseline | 92/150 | 61.33% | 53.35% to 68.75% |
| Gold Baseline | 113/150 | 75.33% | 67.86% to 81.54% |
| Gold-only Logistic Regression | 113/150 | 75.33% | 67.86% to 81.54% |
| Full Logistic Regression | 105/150 | 70.00% | 62.24% to 76.76% |
| Random Forest | 111/150 | 74.00% | 66.44% to 80.36% |
| XGBoost | 110/150 | 73.33% | 65.74% to 79.76% |

Although the observed accuracy of gold-only Logistic Regression decreased from 80.00% in the original experiment to 75.33% in the expanded experiment, the confidence interval became narrower. This is because the expanded test set contains 150 matches instead of 45. The difference in accuracy cannot be attributed to dataset size alone because the patch and test matches also changed.

The full results for all 3 expanded experiments, including all evaluation metrics and individual accuracy confidence intervals, are available in [expanded_results.csv](results/expanded_results.csv).

## Training Dataset Size Comparison

I compared the results from Experiments C and D to determine whether increasing the training dataset from 255 to 850 matches improved performance. Both experiments use the same patch and test matches, so I can compare the models without also changing the patch or test set.

![Training Size Comparison](figures/training_size_comparison.png)

The following table shows the changes in accuracy when increasing the training dataset size. All differences are in percentage points.

| Model | 5 Minutes | 10 Minutes | 15 Minutes |
|---|---:|---:|---:|
| Gold-only Logistic Regression | +0.67 | -0.67 | 0.00 |
| Full Logistic Regression | -3.33 | +0.67 | -1.33 |
| Random Forest | 0.00 | +5.33 | +1.33 |
| XGBoost | -2.00 | +7.33 | +3.33 |

Random Forest and XGBoost showed improvements at 10 and 15 minutes. The largest improvement was XGBoost at 10 minutes, which increased from 60.00% to 67.33%. Its paired 95% bootstrap confidence interval for the difference was 1.33 to 14.00 percentage points. This was the only one of the 12 training size accuracy comparisons with an interval that excluded 0. Random Forest at 10 minutes had an interval that touched 0.

Although classification accuracy did not consistently improve, all 4 machine learning models achieved lower log loss and Brier scores at all 3 timestamps when using the larger training dataset. For example, the 10 minute probability results were:

| Model | Log Loss (255) | Log Loss (850) | Brier Score (255) | Brier Score (850) |
|---|---:|---:|---:|---:|
| Gold-only Logistic Regression | 0.6186 | 0.6146 | 0.2123 | 0.2113 |
| Full Logistic Regression | 0.6520 | 0.6381 | 0.2244 | 0.2192 |
| Random Forest | 0.6318 | 0.6220 | 0.2191 | 0.2140 |
| XGBoost | 0.6553 | 0.6218 | 0.2286 | 0.2135 |

The results suggest that using more training data helped improve the predicted probabilities, even when accuracy did not improve. I only used one random subset of 255 matches, so a different training sample could produce different results.

## Cross-patch Comparison

I compared Experiments B and C to see whether training on newer-patch data improved accuracy when the number of training matches was kept the same.

![Cross-patch Comparison](figures/cross_patch_comparison.png)

11 out of the 12 paired confidence intervals for the accuracy differences included 0. The exception was gold-only Logistic Regression at 5 minutes, which improved by 5.33 percentage points with a 95% confidence interval of 0.67 to 10.67.

Overall, these results suggest that the original models were able to generalize to the newer patch in this sample. However, I cannot conclude that patch differences have no effect because the training samples and player populations may also be different.

## Confidence Intervals

### Accuracy Improvement from 5 to 15 Minutes

I used paired bootstrap comparisons to determine whether prediction accuracy improved from 5 to 15 minutes in Experiment D.

| Model | Accuracy Difference (Percentage Points) | 95% Bootstrap CI |
|---|---:|---:|
| Gold Baseline | +18.67 | 9.33 to 27.33 |
| Gold-only Logistic Regression | +12.67 | 4.00 to 21.33 |
| Full Logistic Regression | +9.33 | -0.67 to 19.33 |
| Random Forest | +11.33 | 2.67 to 20.00 |
| XGBoost | +12.67 | 3.33 to 22.00 |

![Expanded Confidence Intervals](figures/expanded_confidence_intervals.png)

4 out of the 5 comparisons had confidence intervals that excluded 0. This supports my original idea that the winner of a match becomes easier to predict as the game progresses. Full Logistic Regression also improved in observed accuracy, but its confidence interval included 0.

### More Complicated Models vs. Gold-only Logistic Regression

I also compared the 15 minute gold-only Logistic Regression model against the more complicated models in Experiment D.

| Model Compared to Gold-only Logistic Regression | Accuracy Difference (Percentage Points) | 95% Bootstrap CI |
|---|---:|---:|
| Full Logistic Regression | -5.33 | -11.33 to 1.33 |
| Random Forest | -1.33 | -6.67 to 4.00 |
| XGBoost | -2.00 | -8.00 to 4.00 |

Although gold-only Logistic Regression achieved higher observed accuracy than all 3 of these models, their paired confidence intervals all included 0. I cannot confidently conclude that gold-only Logistic Regression is better. However, the results show that a model using only gold difference can be competitive with models using all 11 features.

The individual predictions and all 32 expanded paired comparisons are saved in [expanded_predictions.csv](results/expanded_predictions.csv) and [expanded_comparisons.csv](results/expanded_comparisons.csv). These comparisons are exploratory. The confidence intervals are not adjusted for multiple comparisons and may be affected by matches sharing players.

## Interactive Visualization

I created an [interactive gold difference and win probability graph](figures/interactive_gold.html) using Plotly. The graph uses the 3 gold-only Logistic Regression models trained on the original 255 development matches.

The graph shows the predicted probability that Blue wins at different gold differences at 5, 10, and 15 minutes. Each line covers the range of gold differences observed in its training data. The user can hover over each line to see the predicted probability, zoom into a specific part of the graph, or select the legend to show and hide the different timestamps.

One interesting observation is that the 5 minute curve is steeper than the later curves. This suggests that the same absolute gold advantage can have a different relationship with predicted win probability depending on how far the match has progressed. The observed range of gold differences is also wider at later timestamps. The probabilities are estimates from the trained models and are not guaranteed win rates.

To view the interactive graph, open `figures/interactive_gold.html` in a web browser after cloning the repository. The graph can also be regenerated using `make plots`.

## Limitations and Future Work

Although I expanded the dataset, there are still some limitations to the project. The 3,900 observations only come from 1,300 unique matches. The original test set contains 45 matches and the expanded test set contains 150 matches. Some matches may also share players, so they may not be completely independent. The confidence intervals do not account for this.

I only collected North American Ranked Solo/Duo matches from 2 patches using seed players from 4 ranks. I also excluded matches shorter than 20 minutes. The results may be different for other patches, ranks, regions, or shorter matches.

Some early events occurred unusually frequently in the sampled matches. Although the audits showed that the features match the raw timeline data, this does not necessarily mean the sample represents all ranked matches. The selected frames are also slightly after the exact 5, 10, and 15 minute timestamps.

Some of my exploratory analysis included the test matches. I did not use these matches to fit the models, but if I were to repeat the project, I would keep them separate from exploratory analysis as well. I also only used 1 random subset of 255 newer-patch matches. The bootstrap confidence intervals were not adjusted for multiple comparisons.

At 5 minutes, the models trained on 850 matches performed close to or below the majority baseline. Even at 15 minutes, gold-only Logistic Regression incorrectly predicted 37 out of 150 matches. The models only use team level statistics and do not include champion compositions, player skill, individual role advantages, or events that occur later in the game. Some features may also contain similar information. Because of this, it is difficult to determine how important each feature is individually.

If I were to continue this project, I would collect matches from more patches, ranks, and regions. I would also repeat the training size comparison using different random subsets and investigate whether role specific gold differences and champion compositions improve predictions. Another extension would be to visualize how predicted win probability changes throughout an individual match. I did not implement these extensions in the final project.

## Conclusion

The primary goal of this project was to determine how early the winner of a League of Legends match can be predicted. The results generally showed that match outcomes became easier to predict as the game progressed. In the largest experiment, gold-only Logistic Regression improved from 62.67% accuracy at 5 minutes to 68.00% at 10 minutes and 75.33% at 15 minutes. The paired confidence interval for the improvement from 5 to 15 minutes was 4.00 to 21.33 percentage points.

One of the most interesting findings was that more complicated models did not consistently perform better than simpler models. Gold difference had the highest permutation importance for the original Random Forest models at all 3 timestamps. The gold baseline and gold-only Logistic Regression also performed competitively with the models using all 11 features.

After expanding the dataset, I found that models trained on the original patch could still predict newer-patch matches. Increasing the amount of training data also improved the probability estimates of the machine learning models, although it did not consistently improve their accuracy.

Overall, the results suggest that gold difference is an important predictor of winning and that the final outcome generally becomes more predictable as the match progresses. However, this does not mean that a game is already decided at 15 minutes. Even a model with 75.33% accuracy still incorrectly predicted almost 1 out of every 4 test matches at that timestamp.

## Repository

The main files and folders in the repository are:

- `src/` - Data collection, feature extraction, validation, modeling, evaluation, and visualization scripts.
- `data/processed/` - Processed CSV files for both datasets.
- `splits/` - Saved training, validation, and testing match IDs.
- `results/` - Expanded model results, predictions, and bootstrap comparisons.
- `figures/` - 10 static graphs and 1 interactive graph.
- `tests/` - Automated tests for both datasets.
- `.github/workflows/tests.yml` - GitHub Actions workflow that builds the project and runs the tests.
- `Makefile` and `requirements.txt` - Commands and dependencies needed to reproduce the project.

The raw match and timeline files and Riot API credentials are not included in the repository.
