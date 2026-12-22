"""Models from the GitHub snapshot (Decision Tree and Random Forest)."""
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, mean_squared_error, r2_score
from sklearn.tree import DecisionTreeClassifier

from .config import (
    BASE_FEATURES, JURY_FEATURES, TELEVOTE_FEATURES, POINTS_PER_COUNTRY,
    PREDICTION_YEAR, QUALIFIERS_PER_SEMI, RANDOM_STATE, SEMI_STAGES,
)
from .features import engineer_features
from .data import prepare_final_inputs


def split_features(train, test, columns=BASE_FEATURES):
    means = train[columns].mean()
    return train[columns].fillna(means), test[columns].fillna(means)


def classify_finalists(frame):
    semi = frame[frame["Stage"].isin(SEMI_STAGES)]
    train = semi[semi["Year"] < PREDICTION_YEAR]
    test = semi[semi["Year"] == PREDICTION_YEAR].copy()
    x_train, x_test = split_features(train, test)
    y_train = train["Final_Qual"]
    model = DecisionTreeClassifier(random_state=RANDOM_STATE).fit(x_train, y_train)
    test["Final_Qual_Pred"] = model.predict(x_test)
    test["Final_Qual_Prob"] = model.predict_proba(x_test)[:, 1]
    selected = pd.concat([
        test[test["Stage"] == stage].nlargest(QUALIFIERS_PER_SEMI, "Final_Qual_Prob")
        for stage in SEMI_STAGES
    ]).sort_values("Stage")
    pred = model.predict(x_train)
    metrics = {
        "training_confusion_matrix": confusion_matrix(y_train, pred).tolist(),
        "training_classification_report": classification_report(y_train, pred, output_dict=True),
    }
    return selected[["Country", "Stage", "Final_Qual_Pred", "Final_Qual_Prob"]], metrics


def classification_loyo(frame):
    semi = frame[frame["Stage"].isin(SEMI_STAGES) & (frame["Year"] < PREDICTION_YEAR)]
    records = []
    for year in frame.loc[frame["Year"] < PREDICTION_YEAR, "Year"].unique():
        train, test = semi[semi["Year"] != year], semi[semi["Year"] == year]
        x_train, x_test = split_features(train, test)
        model = DecisionTreeClassifier(random_state=RANDOM_STATE).fit(x_train, train["Final_Qual"])
        records.append({"Year": int(year), "Accuracy": accuracy_score(test["Final_Qual"], model.predict(x_test))})
    return pd.DataFrame(records)


def regress_semifinals(frame):
    train, test, features, filled = engineer_features(frame)
    model = RandomForestRegressor(random_state=RANDOM_STATE).fit(train[features], train["ESC_Score"])
    train_preds = model.predict(train[features])
    metrics = {
        "training_r2": float(r2_score(train["ESC_Score"], train_preds)),
        "training_rmse": float(mean_squared_error(train["ESC_Score"], train_preds) ** 0.5),
    }
    test["Predicted_ESC_Score"] = model.predict(test[features])
    results = {}
    for stage in SEMI_STAGES:
        part = test[test["Stage"] == stage].copy()
        total = len(part) * POINTS_PER_COUNTRY
        part["Normalized_ESC_Score"] = (part["Predicted_ESC_Score"] * (total / part["Predicted_ESC_Score"].sum())).round().astype(int)
        part = part.sort_values("Normalized_ESC_Score", ascending=False)
        part["Rank"] = range(1, len(part) + 1)
        part["Qualified"] = (part["Rank"] <= QUALIFIERS_PER_SEMI).astype(int)
        results[stage] = part[["Rank", "Country", "Normalized_ESC_Score", "Qualified"]]
    return results, metrics, filled


def regression_loyo(frame):
    final = frame[(frame["Year"] < PREDICTION_YEAR) & (frame["Stage"] == "f")]
    records = []
    for year in frame.loc[frame["Year"] < PREDICTION_YEAR, "Year"].unique():
        train, test = final[final["Year"] != year], final[final["Year"] == year]
        x_train, x_test = split_features(train, test)
        model = RandomForestRegressor(random_state=RANDOM_STATE).fit(x_train, train["ESC_Score"])
        rmse = mean_squared_error(test["ESC_Score"], model.predict(x_test)) ** 0.5
        records.append({"Year": int(year), "RMSE": round(rmse, 2)})
    return pd.DataFrame(records)


def predict_final(filled_frame, snapshots):
    frame = prepare_final_inputs(filled_frame, snapshots)
    train, test, _, _ = engineer_features(frame)
    final = test[test["Stage"] == "f"].copy()
    final[JURY_FEATURES + TELEVOTE_FEATURES] = final[JURY_FEATURES + TELEVOTE_FEATURES].fillna(0)

    for label, features in (("Jury_Score", JURY_FEATURES), ("Televote_Score", TELEVOTE_FEATURES)):
        model = RandomForestRegressor(random_state=RANDOM_STATE).fit(train[features], train["ESC_Score"])
        final[label] = model.predict(final[features])

    # Preserve the original two sorts and integer truncation (including ties).
    final["ESC_Score"] = 0.5 * final["Jury_Score"] + 0.5 * final["Televote_Score"]
    final = final.sort_values("ESC_Score", ascending=False).reset_index(drop=True)
    total = len(final) * POINTS_PER_COUNTRY
    for label in ("Jury_Score", "Televote_Score"):
        final[label + "_Scaled"] = final[label] * (total / final[label].sum())
    final["ESC_Score"] = (final["Jury_Score_Scaled"] + final["Televote_Score_Scaled"]).astype(int).round(2)
    final = final.sort_values("ESC_Score", ascending=False).reset_index(drop=True)
    final["Predicted_Rank"] = final.index + 1
    return final[["Predicted_Rank", "Country", "ESC_Score", "Jury_Score_Scaled", "Televote_Score_Scaled"]]
