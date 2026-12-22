import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors
from sklearn.model_selection import GroupShuffleSplit, train_test_split


RANDOM_STATE = 42
SAMPLES_PER_CLASS = 5
SIMILARITY_THRESHOLD = 0.75

random.seed(RANDOM_STATE)

BASE_DIR = Path(__file__).parent
DATASET_PATH = BASE_DIR / "dataset.json"
OUTPUT_DIR = BASE_DIR / "prepared_data"


with open(DATASET_PATH, "r", encoding="utf-8") as file:
    dataset = json.load(file)

print("=" * 60)
print("АНАЛИЗ КАЧЕСТВА DATASET")
print("=" * 60)

print(f"\nВсего примеров: {len(dataset)}")


by_intent = defaultdict(list)

for item in dataset:
    by_intent[item["intent"]].append(item)

print("\nРАСПРЕДЕЛЕНИЕ КЛАССОВ")

for intent, examples in sorted(by_intent.items()):
    print(f"{intent:18} {len(examples):5}")


print("\n" + "=" * 60)
print("СЛУЧАЙНЫЕ ПРИМЕРЫ")
print("=" * 60)

for intent, examples in sorted(by_intent.items()):
    print(f"\n[{intent}]")

    for item in random.sample(
        examples,
        min(SAMPLES_PER_CLASS, len(examples))
    ):
        print(f"  Текст: {item['text']}")
        print(f"  Params: {item['params']}")


print("\n" + "=" * 60)
print("РАСПРЕДЕЛЕНИЕ ПАРАМЕТРОВ")
print("=" * 60)

for intent, examples in sorted(by_intent.items()):
    parameter_values = defaultdict(Counter)

    for item in examples:
        for key, value in item["params"].items():
            parameter_values[key][str(value)] += 1

    if not parameter_values:
        continue

    print(f"\n[{intent}]")

    for key, counter in parameter_values.items():
        print(f"  {key}: {len(counter)} уникальных значений")
        print(f"  Частые значения: {counter.most_common(10)}")


print("\n" + "=" * 60)
print("ПОИСК ПОХОЖИХ КОМАНД")
print("=" * 60)

texts = [item["text"] for item in dataset]
labels = [item["intent"] for item in dataset]

vectorizer = TfidfVectorizer(
    analyzer="char",
    ngram_range=(2, 5),
    min_df=2,
    max_features=100000,
)

X = vectorizer.fit_transform(texts)

neighbors = NearestNeighbors(
    n_neighbors=min(6, len(dataset)),
    metric="cosine",
    algorithm="brute",
)

neighbors.fit(X)

distances, indices = neighbors.kneighbors(X)

similar_pairs = []
seen_pairs = set()

for i in range(len(dataset)):
    for distance, j in zip(distances[i][1:], indices[i][1:]):
        if labels[i] == labels[j]:
            continue

        similarity = 1 - distance

        if similarity < SIMILARITY_THRESHOLD:
            continue

        pair = tuple(sorted((i, j)))

        if pair in seen_pairs:
            continue

        seen_pairs.add(pair)

        similar_pairs.append(
            (similarity, i, j)
        )

similar_pairs.sort(reverse=True)

print(
    f"\nНайдено подозрительно похожих пар: "
    f"{len(similar_pairs)}"
)

for similarity, i, j in similar_pairs[:20]:
    print(f"\nСходство: {similarity:.3f}")
    print(f"  [{labels[i]}] {texts[i]}")
    print(f"  [{labels[j]}] {texts[j]}")


print("\n" + "=" * 60)
print("РАЗДЕЛЕНИЕ ДАТАСЕТА")
print("=" * 60)

splits = {
    "train": [],
    "validation": [],
    "test": [],
}

has_template_ids = all(
    "template_id" in item
    for item in dataset
)

for intent, examples in sorted(by_intent.items()):

    if has_template_ids:
        groups = [
            item["template_id"]
            for item in examples
        ]

        indices = list(range(len(examples)))

        first_split = GroupShuffleSplit(
            n_splits=1,
            test_size=0.10,
            random_state=RANDOM_STATE,
        )

        train_val_idx, test_idx = next(
            first_split.split(indices, groups=groups)
        )

        remaining_groups = [
            groups[i] for i in train_val_idx
        ]

        second_split = GroupShuffleSplit(
            n_splits=1,
            test_size=1 / 9,
            random_state=RANDOM_STATE,
        )

        train_local, val_local = next(
            second_split.split(
                train_val_idx,
                groups=remaining_groups,
            )
        )

        train_idx = [train_val_idx[i] for i in train_local]
        val_idx = [train_val_idx[i] for i in val_local]

    else:
        indices = list(range(len(examples)))

        train_val_idx, test_idx = train_test_split(
            indices,
            test_size=0.10,
            random_state=RANDOM_STATE,
        )

        train_idx, val_idx = train_test_split(
            train_val_idx,
            test_size=1 / 9,
            random_state=RANDOM_STATE,
        )

    splits["train"].extend(
        examples[i] for i in train_idx
    )
    splits["validation"].extend(
        examples[i] for i in val_idx
    )
    splits["test"].extend(
        examples[i] for i in test_idx
    )


OUTPUT_DIR.mkdir(exist_ok=True)

for name, examples in splits.items():
    path = OUTPUT_DIR / f"{name}.json"

    with open(path, "w", encoding="utf-8") as file:
        json.dump(
            examples,
            file,
            ensure_ascii=False,
            indent=2,
        )

    print(f"{name:12} {len(examples):5} примеров")


if has_template_ids:
    template_sets = {
        name: {
            f"{item['intent']}:{item['template_id']}"
            for item in examples
        }
        for name, examples in splits.items()
    }

    print("\nПЕРЕСЕЧЕНИЕ ШАБЛОНОВ")

    for first, second in [
        ("train", "validation"),
        ("train", "test"),
        ("validation", "test"),
    ]:
        overlap = (
            template_sets[first]
            & template_sets[second]
        )

        print(f"{first} / {second}: {len(overlap)}")


print("\nРАСПРЕДЕЛЕНИЕ КЛАССОВ ПО ВЫБОРКАМ")

for name, examples in splits.items():
    counts = Counter(
        item["intent"] for item in examples
    )

    print(f"\n[{name}]")

    for intent in sorted(by_intent):
        print(f"  {intent:18} {counts[intent]:5}")

        if counts[intent] == 0:
            raise RuntimeError(
                f"В выборке {name} отсутствует класс {intent}"
            )


print("\n" + "=" * 60)
print("ПОДГОТОВКА ЗАВЕРШЕНА")
print(f"Файлы сохранены в: {OUTPUT_DIR}")
print("=" * 60)