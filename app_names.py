"""Единый словарь приложений для разбора команд, запуска и окон."""

# ключ: (как говорят, названия в «Пуске», имя процесса)
APPS = {
    "notepad": (["блокнот", "нотпад", "ноутпад"], ["блокнот", "notepad"], "notepad"),
    "calc": (["калькулятор", "калькулятором"], ["калькулятор", "calculator"], "calculatorapp"),
    "explorer": (["проводник", "мой компьютер", "эксплоурер", "эксплорер",
                  "покажи содержимое моих файлов", "открой мои файлы",
                  "покажи мои файлы", "открой проводник с файлами"],
                 ["проводник", "file explorer"], "explorer"),
    "discord": (["дискорд", "дс", "дис"], ["discord"], "discord"),
    "telegram": (["телеграм", "телега", "телегу", "тг"],
                 ["telegram", "telegram desktop"], "telegram"),
    "vscode": (["вс код", "вскод", "вижуал студио код", "редактор кода",
                "vs code", "visual studio code"], ["visual studio code"], "code"),
    "chrome": (["хром"], ["google chrome"], "chrome"),
    "steam": (["стим"], ["steam"], "steamwebhelper"),
    "dota": (["дота", "доту", "доту 2"], ["dota 2"], "dota2"),
    "cs2": (["кс", "кс 2"], ["counter-strike 2"], "cs2"),
    "photoshop": (["фотошоп"], ["adobe photoshop", "photoshop"], "photoshop"),
    "obs": (["обс"], ["obs studio"], "obs64"),
    "yandex_browser": (["яндекс браузер"],
                       ["yandex", "yandex browser", "яндекс браузер"], "browser"),
}


def lookup(name: str):
    """Запись приложения по ключу или любому из названий."""
    for key, (spoken, titles, process) in APPS.items():
        if name == key or name in spoken or name in titles:
            return key, spoken, titles, process
    return None
