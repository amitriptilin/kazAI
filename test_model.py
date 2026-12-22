import joblib
import numpy as np

from pathlib import Path

from extract_params import extract_params

BASE_DIR = Path(__file__).parent
MODEL_PATH = BASE_DIR / "kazai_model.joblib"


data = joblib.load(MODEL_PATH)

vectorizer = data["vectorizer"]
model = data["model"]



def predict_intent(text: str):
    text_vector = vectorizer.transform([text])

    probabilities = model.predict_proba(text_vector)[0]

    top_indices = np.argsort(probabilities)[::-1][:3]

    best_index = top_indices[0]
    second_index = top_indices[1]

    predicted_intent = model.classes_[best_index]

    confidence = probabilities[best_index]
    second_confidence = probabilities[second_index]

    margin = confidence - second_confidence

    if confidence < 0.60:
        status = "LOW_CONFIDENCE"
    elif margin < 0.15:
        status = "AMBIGUOUS"
    else:
        status = "CONFIDENT"

    return (
        predicted_intent,
        confidence,
        margin,
        status,
        top_indices,
        probabilities,
    )



def main():
    print("=" * 50)
    print("kazAI — ТЕСТИРОВАНИЕ МОДЕЛИ")
    print("Для выхода введи: exit")
    print("=" * 50)

    while True:
        text = input("\nТы: ").strip()

        if text.lower() == "exit":
            print("Завершение тестирования.")
            break

        if not text:
            continue

        intent, confidence, margin, status, top_indices, probabilities = predict_intent(text)
        params = extract_params(text, intent)

        print(f"\nkazAI: {intent}")
        print(f"Уверенность: {confidence:.2%}")

        print(f"Разница Top-1 и Top-2: {margin:.2%}")
        print(f"Статус: {status}")
        print(f"Параметры: {params}")
        
        print("\nTop-3:")
        for index in top_indices:
            class_name = model.classes_[index]
            probability = probabilities[index]

            print(f"  {class_name}: {probability:.2%}")


if __name__ == "__main__":
    main()
