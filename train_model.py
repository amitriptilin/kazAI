import json
import random
import joblib

import numpy as np

from pathlib import Path
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

RANDOM_STATE = 42

random.seed(RANDOM_STATE)
np.random.seed(RANDOM_STATE)

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "prepared_data"


def load_dataset(filename):
    path = DATA_DIR / filename

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data

train_data = load_dataset("train.json")
validation_data = load_dataset("validation.json")
test_data = load_dataset("test.json")

X_train = [item["text"] for item in train_data]
y_train = [item["intent"] for item in train_data]

X_val = [item["text"] for item in validation_data]
y_val = [item["intent"] for item in validation_data]

X_test = [item["text"] for item in test_data]
y_test = [item["intent"] for item in test_data]

vectorizer = TfidfVectorizer(
    analyzer="char",
    ngram_range=(2, 5),
    min_df=2,
    max_features=100_000,
    sublinear_tf=True,
)

X_train_tfidf = vectorizer.fit_transform(X_train)

X_val_tfidf = vectorizer.transform(X_val)
X_test_tfidf = vectorizer.transform(X_test)


model = LogisticRegression(
    max_iter=1000,
    C=5.0,
    class_weight="balanced",
    random_state=RANDOM_STATE,
)

model.fit(X_train_tfidf, y_train)

MODEL_PATH = BASE_DIR / "kazai_model.joblib"

joblib.dump(
    {
        "vectorizer": vectorizer,
        "model": model,
    },
    MODEL_PATH,
)

print(f"\nМодель сохранена: {MODEL_PATH}")


# ==========================================
# VALIDATION
# ==========================================

val_predictions = model.predict(X_val_tfidf)

print("\n" + "=" * 50)
print("VALIDATION")
print("=" * 50)

cm = confusion_matrix(
    y_val,
    val_predictions,
    labels=model.classes_,
)

print("\nМатрица ошибок:")
print("Классы:", list(model.classes_))

for label, row in zip(model.classes_, cm):
    print(f"{label:20}", row)

print("\nМетрики:")
print(classification_report(
    y_val,
    val_predictions,
    zero_division=0,
))

print("\nОшибочные предсказания:")

errors = []

for text, true_label, predicted_label in zip(
    X_val,
    y_val,
    val_predictions,
):
    if true_label != predicted_label:
        errors.append((text, true_label, predicted_label))

if errors:
    for text, true_label, predicted_label in errors:
        print(
            f"Текст: {text}\n"
            f"Правильный класс: {true_label}\n"
            f"Предсказанный класс: {predicted_label}\n"
            f"{'-' * 50}"
        )
else:
    print("Ошибок нет")


# ==========================================
# TEST
# ==========================================

test_predictions = model.predict(X_test_tfidf)

print("\n" + "=" * 50)
print("TEST")
print("=" * 50)

cm_test = confusion_matrix(
    y_test,
    test_predictions,
    labels=model.classes_,
)

print("\nМатрица ошибок:")
print("Классы:", list(model.classes_))

for label, row in zip(model.classes_, cm_test):
    print(f"{label:20}", row)

print("\nМетрики:")
print(classification_report(
    y_test,
    test_predictions,
    zero_division=0,
))

print("\nОшибочные предсказания:")

test_errors = []

for text, true_label, predicted_label in zip(
    X_test,
    y_test,
    test_predictions,
):
    if true_label != predicted_label:
        test_errors.append((text, true_label, predicted_label))

if test_errors:
    for text, true_label, predicted_label in test_errors:
        print(
            f"Текст: {text}\n"
            f"Правильный класс: {true_label}\n"
            f"Предсказанный класс: {predicted_label}\n"
            f"{'-' * 50}"
        )
else:
    print("Ошибок нет")
