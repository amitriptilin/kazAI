
import json
from collections import Counter

from actions import ACTION_SCHEMA

with open("dataset.json", "r", encoding="utf-8") as file:
    dataset = json.load(file)

print("Всего примеров:", len(dataset))

intents = Counter(item["intent"] for item in dataset)
print("\nРаспределение классов:")
for intent, count in sorted(intents.items()):
    print(f"{intent}: {count}")

texts = [item["text"] for item in dataset]
print("\nУникальных текстов:", len(set(texts)))
print("Пустых текстов:", sum(not text.strip() for text in texts))

errors = []

for i, item in enumerate(dataset):
    intent = item.get("intent")
    params = item.get("params")
    
    if intent not in ACTION_SCHEMA and intent != "chat_fallback":
        errors.append(f"#{i}: неизвестный intent {intent}")
        continue

    if not isinstance(item.get("text"), str) or not item["text"].strip():
        errors.append(f"#{i}: некорректный text")
        continue

    if not isinstance(params, dict):
        errors.append(f"#{i}: params не является dict")
        continue

    if intent == "chat_fallback":
        if params:
            errors.append(f"#{i}: chat_fallback должен иметь пустые params")
        continue

    schema = ACTION_SCHEMA[intent]

    if set(params) != set(schema):
        errors.append(f"#{i}: неправильные ключи params для {intent}")
        continue

    for key, (expected_type, constraint) in schema.items():
        value = params[key]

        if not isinstance(value, expected_type) or (
            expected_type is int and isinstance(value, bool)
        ):
            errors.append(f"#{i}: неправильный тип {key}={value!r}")
            continue

        if isinstance(constraint, tuple):
            if not constraint[0] <= value <= constraint[1]:
                errors.append(f"#{i}: значение {key} вне диапазона")
        elif isinstance(constraint, list):
            if value not in constraint:
                errors.append(f"#{i}: недопустимое значение {key}={value!r}")
        elif isinstance(constraint, str):
            import re
            if not re.match(constraint, value):
                errors.append(f"#{i}: некорректное значение {key}={value!r}")

print("\nОшибок:", len(errors))

for error in errors[:30]:
    print(error)

if not errors:
    print("\nДАТАСЕТ ПРОШЁЛ ПРОВЕРКУ")
