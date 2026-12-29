import re
import joblib

from pathlib import Path

from extract_params import extract_params, BROWSER_SITES
from validate_params import validate_params

from text_normalizer import normalize_text


BASE_DIR = Path(__file__).parent
MODEL_PATH = BASE_DIR / "kazai_model.joblib"

data = joblib.load(MODEL_PATH)

vectorizer = data["vectorizer"]
model = data["model"]


CONFIDENCE_THRESHOLD = 0.60
MARGIN_THRESHOLD = 0.15


UNSUPPORTED_PATTERNS = [
    r"\bвыключи компьютер\b",
    r"\bвыключи пк\b",
    r"\bвыключи ноутбук\b",
    r"\bвыруби компьютер\b",
    r"\bзаверши работу\b",
    r"\bперезагрузи компьютер\b",
    r"\bперезагрузи пк\b",
    r"\bне (открывай|запускай|включай|выключай|блокируй|делай|ставь|меняй)",
    r"\bне (закрывай|сворачивай|разворачивай|перемещай|переключай)",
]


YANDEX_MUSIC = re.compile(
    r"\b(включи|открой|открыть|запусти|запустить|вруби)\b.*"
    r"(\b(яндекс\w*|yandex)[\s.-]*(музык\w*|music)\b"
    r"|\bмузык\w* (в|на) яндекс\w*)",
    re.IGNORECASE,
)


OPEN_COMMAND = re.compile(
    r"^(?:пожалуйста )?(?:открой|открыть|запусти|запустить)(?: мне)? (.+)"
)
NOT_APP = re.compile(r"http|www|\.(ru|com|org)\b|сайт|страниц|интернет|вкладк|музык|трек|песн")


WINDOW_COMMANDS = (
    ("close", r"закрой|закрыть"),
    ("focus", r"(?:переключись|переключи|перейди) (?:на|в)"),
    ("minimize", r"сверни|свернуть"),
    ("maximize", r"разверни|развернуть"),
)


def window_command(text: str) -> dict | None:
    text = re.sub(r"^пожалуйста |[ ,]+пожалуйста$|[.!?]+$", "", text)

    moved = re.match(
        r"(?:перемести|передвинь) (.+?) (?:в|на)?\s*(влево|вправо|левую|правую)",
        text,
    )
    if moved:
        side = "left" if moved.group(2) in ("влево", "левую") else "right"
        return {"action": side, "target": moved.group(1)}

    for action, verbs in WINDOW_COMMANDS:
        found = re.match(rf"(?:{verbs}) (?:окно |приложение )?(.+)", text)
        if found:
            return {"action": action, "target": found.group(1)}

    return None


def process_command(text: str) -> dict:
    text = normalize_text(text)

    if not text:
        return {
            "status": "EMPTY",
            "message": "Пустая команда",
        }

    for pattern in UNSUPPORTED_PATTERNS:
        if re.search(pattern, text):
            return {
                "status": "UNSUPPORTED",
                "message": "Эта команда пока не поддерживается",
            }

    # Явное правило: модель путает Яндекс Музыку с сайтом Яндекса
    if YANDEX_MUSIC.search(text):
        return {
            "status": "READY",
            "intent": "open_app",
            "params": {"app_name": "yandex_music"},
            "confidence": 1.0,
            "margin": 1.0,
            "message": "Команда прошла проверку",
        }

    # «Открой/запусти X»: любое приложение, кроме сайтов и музыки
    command = OPEN_COMMAND.search(text)

    if command and not NOT_APP.search(command.group(1)):
        params = extract_params(text, "open_app")
        name = params.get("app_name", "")

        if name and name not in BROWSER_SITES and name != "браузер":
            return {
                "status": "READY",
                "intent": "open_app",
                "params": params,
                "confidence": 1.0,
                "margin": 1.0,
                "message": "Команда прошла проверку",
            }

    window = window_command(text)
    if window:
        return {"status": "READY", "intent": "window_control",
                "params": window, "confidence": 1.0, "margin": 1.0,
                "message": "Команда прошла проверку"}

    text_vector = vectorizer.transform([text])
    probabilities = model.predict_proba(text_vector)[0]

    top_indices = probabilities.argsort()[::-1][:2]

    best_index = top_indices[0]
    second_index = top_indices[1]

    intent = str(model.classes_[best_index])

    confidence = float(probabilities[best_index])
    second_confidence = float(probabilities[second_index])

    margin = confidence - second_confidence

    if (
        confidence < CONFIDENCE_THRESHOLD
        or margin < MARGIN_THRESHOLD
    ):
        return {
            "status": "UNCERTAIN",
            "intent": intent,
            "confidence": confidence,
            "margin": margin,
            "message": "Не удалось уверенно определить команду",
        }

    if intent == "chat_fallback":
        return {
            "status": "CHAT",
            "intent": intent,
            "confidence": confidence,
            "message": "Команда не требует системного действия",
        }

    params = extract_params(text, intent)

    is_valid, message = validate_params(intent, params)

    if not is_valid:
        return {
            "status": "NEEDS_CLARIFICATION",
            "intent": intent,
            "params": params,
            "confidence": confidence,
            "message": message,
        }

    return {
        "status": "READY",
        "intent": intent,
        "params": params,
        "confidence": confidence,
        "margin": margin,
        "message": "Команда прошла проверку",
    }


if __name__ == "__main__":
    print("=" * 50)
    print("kazAI — PIPELINE")
    print("Для выхода введи: exit")
    print("=" * 50)

    while True:
        text = input("\nТы: ").strip()

        if text.lower() == "exit":
            print("Завершение работы.")
            break

        result = process_command(text)

        print("\nkazAI:", result)
