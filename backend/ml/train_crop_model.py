"""
Train a RandomForestClassifier on Crop_recommendation.csv (1,400 rows, 13 crops)
and export both:
  - crop_model.joblib  (standard scikit-learn model)
  - crop_model.json    (compact pure-Python tree ensemble for zero-dependency Vercel inference)
"""
import json
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

ML_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(ML_DIR, "Crop_recommendation.csv")
JOBLIB_PATH = os.path.join(ML_DIR, "crop_model.joblib")
JSON_PATH = os.path.join(ML_DIR, "crop_model.json")

SEASONS = ["rainy", "winter", "spring", "summer"]
FEATURE_NAMES = [
    "temperature",
    "humidity",
    "ph",
    "water_availability",
    "season_rainy",
    "season_winter",
    "season_spring",
    "season_summer",
]


def prepare_features(df: pd.DataFrame) -> np.ndarray:
    """Convert raw dataframe into numeric feature matrix."""
    season_lower = df["season"].astype(str).str.strip().str.lower()
    cols = [
        df["temperature"].astype(float).values,
        df["humidity"].astype(float).values,
        df["ph"].astype(float).values,
        df["water availability"].astype(float).values,
    ]
    for s in SEASONS:
        cols.append((season_lower == s).astype(float).values)
    return np.column_stack(cols)


def export_tree(tree_estimator) -> list:
    """Export a fitted DecisionTreeClassifier node list in a compact JSON format."""
    t = tree_estimator.tree_
    nodes = []
    for i in range(t.node_count):
        left = int(t.children_left[i])
        right = int(t.children_right[i])
        if left == -1 and right == -1:
            counts = t.value[i][0]
            total = float(counts.sum()) or 1.0
            probs = [round(float(c) / total, 4) for c in counts]
            # Keep only non-zero entries as [class_index, prob] to keep JSON small
            sparse = [[idx, p] for idx, p in enumerate(probs) if p > 0]
            nodes.append([sparse])
        else:
            nodes.append([
                int(t.feature[i]),
                round(float(t.threshold[i]), 4),
                left,
                right,
            ])
    return nodes


def predict_json_model(model_data: dict, x: list[float]) -> list[float]:
    """Pure-Python RandomForest predict_proba matching scikit-learn."""
    n_classes = len(model_data["classes"])
    totals = [0.0] * n_classes
    trees = model_data["trees"]
    for tree in trees:
        idx = 0
        while True:
            node = tree[idx]
            if len(node) == 1:
                for cls_idx, prob in node[0]:
                    totals[cls_idx] += prob
                break
            feat, thresh, left, right = node
            idx = left if x[feat] <= thresh else right
    n_trees = float(len(trees))
    return [t / n_trees for t in totals]


def main():
    df = pd.read_csv(DATA_PATH)
    X = prepare_features(df)
    y = df["label"].astype(str).str.strip().str.lower().values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=50,
        max_depth=12,
        random_state=42,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    test_acc = float(accuracy_score(y_test, y_pred))

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(clf, X, y, cv=cv)
    cv_mean = float(cv_scores.mean())

    # Refit on full dataset for best production predictions
    clf_full = RandomForestClassifier(
        n_estimators=50,
        max_depth=12,
        random_state=42,
    )
    clf_full.fit(X, y)

    joblib.dump(
        {"model": clf_full, "features": FEATURE_NAMES, "classes": list(clf_full.classes_)},
        JOBLIB_PATH,
    )

    export_data = {
        "model_type": "RandomForestClassifier",
        "dataset": "Crop_recommendation.csv (1,400 rows, 13 crops)",
        "features": FEATURE_NAMES,
        "classes": [str(c) for c in clf_full.classes_],
        "n_estimators": len(clf_full.estimators_),
        "max_depth": 12,
        "test_accuracy": round(test_acc, 4),
        "cv_accuracy_5fold": round(cv_mean, 4),
        "trees": [export_tree(est) for est in clf_full.estimators_],
    }

    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(export_data, f, separators=(",", ":"))

    # Verify exact parity between sklearn and pure-Python JSON inference
    max_diff = 0.0
    sk_probs = clf_full.predict_proba(X_test)
    for row, sk_p in zip(X_test, sk_probs):
        py_p = predict_json_model(export_data, row.tolist())
        diff = max(abs(a - b) for a, b in zip(sk_p, py_p))
        if diff > max_diff:
            max_diff = diff

    size_kb = os.path.getsize(JSON_PATH) / 1024
    print(f"Samples: {len(df)} | Crops: {len(clf_full.classes_)}")
    print(f"Test Accuracy: {test_acc * 100:.2f}% | 5-Fold CV Accuracy: {cv_mean * 100:.2f}%")
    print(f"JSON Model Size: {size_kb:.1f} KB | Max prob diff vs sklearn: {max_diff:.6f}")


if __name__ == "__main__":
    main()
