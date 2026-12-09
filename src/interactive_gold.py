import json
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

data = pd.read_csv("data/processed/match_features.csv")

with open("splits/match_split.json", "r") as file:
    splits = json.load(file)

train_ids = splits["train"] + splits["validation"]

fig = go.Figure()

for minute in [5, 10, 15]:

    minute_data = data[data["minute"] == minute]

    train_data = minute_data[
        minute_data["match_id"].isin(train_ids)
    ]

    features = ["gold_diff"]

    X_train = train_data[features]
    y_train = train_data["blue_win"]

    scaler = StandardScaler()

    X_train_scaled = scaler.fit_transform(X_train)

    model = LogisticRegression(max_iter=1000)

    model.fit(X_train_scaled, y_train)

    minimum_gold = train_data["gold_diff"].min()
    maximum_gold = train_data["gold_diff"].max()

    gold_values = np.linspace(
        minimum_gold,
        maximum_gold,
        200
    )

    gold_data = pd.DataFrame()

    gold_data["gold_diff"] = gold_values

    gold_scaled = scaler.transform(gold_data)

    probabilities = model.predict_proba(gold_scaled)[:, 1]

    fig.add_trace(
        go.Scatter(
            x=gold_values,
            y=probabilities * 100,
            mode="lines",
            name=str(minute) + " Minutes",
            hovertemplate="Gold Difference: %{x:,.0f}<br>Win Probability: %{y:.2f}%"
        )
    )

fig.add_hline(y=50, line_dash="dash")
fig.add_vline(x=0, line_dash="dash")

fig.update_layout(
    title="Gold Difference vs. Predicted Win Probability",
    xaxis_title="Gold Difference (Blue - Red)",
    yaxis_title="Predicted Blue Team Win Probability (%)",
    template="plotly_white",
    hovermode="closest"
)

fig.update_yaxes(range=[0, 100])

fig.write_html("figures/interactive_gold.html")

print("Saved graph to figures/interactive_gold.html")