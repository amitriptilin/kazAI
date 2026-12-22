import json
from pathlib import Path

from pipeline import process_command

BASE_DIR = Path(__file__).parent
TESTS_PATH = BASE_DIR / "manual_tests.json"


with open(TESTS_PATH, "r", encoding="utf-8") as file:
    tests = json.load(file)


total = len(tests)
passed = 0

print("=" * 60)
print("kazAI — MANUAL EVALUATION")
print("=" * 60)

for index, test in enumerate(tests, start=1):
    text = test["text"]
    expected_intent = test["expected_intent"]
    expected_params = test["expected_params"]

    result = process_command(text)

    actual_intent = result.get("intent")
    actual_params = result.get("params", {})

    intent_correct = actual_intent == expected_intent
    params_correct = actual_params == expected_params

    success = (
        intent_correct
        and params_correct
        and result.get("status") == "READY"
        if expected_intent != "chat_fallback"
        else intent_correct and result.get("status") == "CHAT"
    )

    if success:
        passed += 1

    print(f"\n[{index}/{total}] {text}")
    print(f"Ожидалось: {expected_intent} | {expected_params}")
    print(f"Получено:  {result}")
    print("Результат:", "PASS" if success else "FAIL")

print("\n" + "=" * 60)
print(f"ИТОГ: {passed}/{total}")
print(f"ACCURACY: {passed / total * 100:.2f}%")
print("=" * 60)