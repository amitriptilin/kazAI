import re


WORD_CORRECTIONS = {
    "выклчи": "выключи",
    "выыключи": "выключи",
    "следущий": "следующий",
    "предедущий": "предыдущий",
    "включи": "включи",
    "восгтанови": "восстанови",
    "усгтанови": "установи",
}


def normalize_text(text: str) -> str:
    text = text.lower().strip()

    words = text.split()

    normalized_words = [
        WORD_CORRECTIONS.get(word, word)
        for word in words
    ]

    text = " ".join(normalized_words)

    text = re.sub(r"\s+", " ", text)

    return text

if __name__ == "__main__":
    tests = [
        "ВЫКЛЧИ ЗВУК",
        "следущий трек",
        "выыключи компьютер",
        "открой дискорд",
    ]

    for text in tests:
        print(text, "->", normalize_text(text))