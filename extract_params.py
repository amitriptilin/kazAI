import re


APP_ALIASES = {
    "notepad": ["блокнот", "нотпад", "ноутпад"],
    "calc": ["калькулятор", "калькулятором"],
    "explorer": [
        "проводник",
        "мой компьютер",
        "эксплоурер",
        "эксплорер",
        "покажи содержимое моих файлов",
        "открой мои файлы",
        "покажи мои файлы",
        "открой проводник с файлами",
    ],
    "discord": ["дискорд", "дс", "дис"],
    "telegram": ["телеграм", "телегу", "тг"],
    "vscode": ["вс код", "вскод", "вижуал студио код", "редактор кода"],
}


BROWSER_SITES = {
    "google": "https://google.com",
    "гугл": "https://google.com",
    "яндекс": "https://ya.ru",
    "youtube": "https://youtube.com",
    "ютуб": "https://youtube.com",
    "github": "https://github.com",
    "гитхаб": "https://github.com",
    "wikipedia": "https://wikipedia.org",
    "википедия": "https://wikipedia.org",
}


def contains_word(text: str, words: list[str]) -> bool:
    return any(
        re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text)
        for word in words
    )

def extract_app_name(text: str) -> str:
    """Извлекает название приложения из пользовательской команды."""

    text = text.strip()

    prefixes = [
        r"^(?:пожалуйста\s+)",
        r"^(?:можешь\s+)",
        r"^(?:открой|открыть|запусти|запустить|включи|стартуй)\s+",
        r"^(?:мне\s+)",
        r"^(?:приложение\s+)",
    ]

    changed = True

    while changed:
        changed = False

        for pattern in prefixes:
            updated_text = re.sub(
                pattern,
                "",
                text,
                count=1,
                flags=re.IGNORECASE,
            )

            if updated_text != text:
                text = updated_text
                changed = True
                break

    text = re.sub(r"^[\s,.:;!?-]+|[\s,.:;!?-]+$", "", text)
    text = re.sub(r"\s+", " ", text)

    return text


def extract_params(text: str, intent: str) -> dict:
    params = {}
    text = text.lower().strip()

    if intent == "set_volume":
        match = re.search(r"\b(\d{1,3})\b", text)

        if match is None:
            return {}

        level = int(match.group(1))

        if not 0 <= level <= 100:
            return {}

        params["level"] = level

    elif intent == "open_app":
        for app_name, aliases in APP_ALIASES.items():
            for alias in sorted(aliases, key=len, reverse=True):
                if contains_word(text, [alias]):
                    params["app_name"] = app_name
                    return params

        app_name = extract_app_name(text)

        if app_name:
            params["app_name"] = app_name

    elif intent == "mute_volume":
        mute_words = [
            "выключи",
            "отключи",
            "заглуши",
            "замьюти",
            "без звука",
            "убери звук",
            "ничего не слышно",
            "ничего не было слышно",
        ]

        unmute_words = [
            "включи",
            "восстанови",
            "размьюти",
            "верни звук",
            "верни мне звук",
            "хватит выключенного звука",
            "со звуком",
        ]

        if contains_word(text, mute_words):
            params["mute"] = True

        elif contains_word(text, unmute_words):
            params["mute"] = False

    elif intent == "media_control":
        next_words = [
            "следующий",
            "следующую",
            "дальше",
            "вперёд",
            "вперед",
            "композицию",
        ]

        prev_words = [
            "предыдущий",
            "предыдущую",
            "назад",
            "прошлый",
            "песню",
        ]

        pause_words = [
            "пауза",
            "плей",
            "продолжи",
            "воспроизведи",
            "воспроизведение",
            "останови",
            "музыку",
        ]

        if contains_word(text, next_words):
            params["command"] = "next"

        elif contains_word(text, prev_words):
            params["command"] = "prev"

        elif contains_word(text, pause_words):
            params["command"] = "play_pause"

    elif intent == "open_browser":
        url_match = re.search(r"https?://[^\s]+", text)

        if url_match:
            url = url_match.group(0).rstrip(".,!?")
            params["url"] = url
            return params

        for alias, url in BROWSER_SITES.items():
            if contains_word(text, [alias]):
                params["url"] = url
                return params

        params["url"] = "https://google.com"

    return params



if __name__ == "__main__":
    tests = [
        ("поставь громкость на 70", "set_volume"),
        ("открой дискорд", "open_app"),
        ("выключи звук", "mute_volume"),
        ("включи звук", "mute_volume"),
        ("следующий трек", "media_control"),
        ("предыдущий трек", "media_control"),
        ("поставь музыку на паузу", "media_control"),
        ("открой ютуб", "open_browser"),
        ("открой https://github.com", "open_browser"),
        ("открой браузер", "open_browser"),
        ("сделай скриншот", "take_screenshot"),
        ("заблокируй компьютер", "lock_pc"),
        ("покажи содержимое моих файлов", "open_app"),
        ("открой мои файлы", "open_app"),
        ("покажи мои файлы", "open_app"),
        ("запусти Steam", "open_app"),
        ("открой Яндекс Музыку", "open_app"),
        ("открой мне Telegram", "open_app"),
        ("запусти Visual Studio Code", "open_app"),
    ]

    for text, intent in tests:
        print(
            f"{text} -> {intent}: "
            f"{extract_params(text, intent)}"
        )