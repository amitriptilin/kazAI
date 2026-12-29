"""Запуск установленных приложений.

Защита: запускается только то, что Windows показывает в Get-StartApps.
Текст пользователя никогда не становится путём или командой.
"""
import json
import os
import re
import subprocess
from difflib import SequenceMatcher

# Что как называется в меню «Пуск»
ALIASES = {
    "notepad": ("блокнот", "notepad"),
    "calc": ("калькулятор", "calculator"),
    "explorer": ("проводник", "file explorer"),
    "telegram": ("telegram", "telegram desktop"),
    "vscode": ("visual studio code",),
    "хром": ("google chrome",),
    "стим": ("steam",),
    "доту": ("dota 2",), "дота": ("dota 2",), "доту 2": ("dota 2",),
    "кс": ("counter-strike 2",), "кс 2": ("counter-strike 2",),
    "фотошоп": ("adobe photoshop", "photoshop"),
    "обс": ("obs studio",),
    "яндекс браузер": ("yandex", "yandex browser", "яндекс браузер"),
}

# Программы, которыми можно сломать систему или выполнить что угодно
BLOCKED_EXE = {
    "cmd", "powershell", "powershell_ise", "pwsh", "wt", "bash", "wsl",
    "regedit", "diskpart", "format", "mmc", "mshta", "wscript", "cscript",
    "rundll32", "msiexec", "msconfig", "cleanmgr", "shutdown", "python",
    "pythonw",
}
BLOCKED_WORDS = (
    "powershell", "командная строка", "command prompt", "terminal",
    "терминал", "реестр", "registry", "uninstall", "удалить", "деинстал",
    "setup", "installer", "установщик", "выполнить", "администрирован",
    "управление компьютером", "управление дисками", "конфигурация системы",
    "планировщик", "службы", "очистка диска", "восстановлени", "git bash",
    "git cmd",
)
GAME_LINKS = ("steam://rungameid/", "com.epicgames.launcher://apps/")


def normalize(name: str) -> str:
    name = name.casefold().replace("ё", "е")
    return " ".join(re.sub(r"[^\w\s-]", " ", name).split())


TRANSLIT = str.maketrans(dict(zip(
    "абвгдежзийклмнопрстуфхцчшщъыьэюя",
    ["a", "b", "v", "g", "d", "e", "zh", "z", "i", "y", "k", "l", "m", "n",
     "o", "p", "r", "s", "t", "u", "f", "h", "ts", "ch", "sh", "sch", "",
     "y", "", "e", "yu", "ya"],
)))


def is_safe(app: dict) -> bool:
    name, app_id = normalize(app["Name"]), app["AppID"].casefold()

    if any(word in name for word in BLOCKED_WORDS):
        return False

    if "://" in app_id:  # из ссылок разрешаем только запуск игр
        return app_id.startswith(GAME_LINKS)

    file = app_id.rsplit("\\", 1)[-1]
    stem, extension = os.path.splitext(file)

    if extension in {".bat", ".ps1", ".vbs", ".js", ".msc", ".cpl", ".reg",
                     ".chm", ".html", ".htm", ".txt", ".pdf", ".url"}:
        return False

    return (stem if extension == ".exe" else file) not in BLOCKED_EXE


def installed_apps() -> list[dict]:
    script = (
        "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
        "Get-StartApps | ConvertTo-Json -Compress"
    )
    output = subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        capture_output=True, encoding="utf-8", timeout=15, check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).stdout
    apps = json.loads(output)
    return apps if isinstance(apps, list) else [apps]


def find(query: str, apps: list[dict]) -> list[dict]:
    """От точного совпадения к похожему. Возвращает лучший уровень."""
    query = normalize(re.sub(r"^(программу|игру)\s+|\s+пожалуйста$", "", query))
    wanted = {normalize(n) for n in ALIASES.get(query, (query,))}
    wanted |= {n.translate(TRANSLIT) for n in wanted}
    names = [(normalize(app["Name"]), app) for app in apps]

    levels = (
        lambda name, w: name == w,
        lambda name, w: len(w) >= 4 and f" {w} " in f" {name} ",
        lambda name, w: len(w) >= 5
        and SequenceMatcher(None, name, w).ratio() >= 0.8,
    )
    for matches in levels:
        found = {name: app for name, app in names
                 if any(matches(name, w) for w in wanted)}
        if found:
            return list(found.values())

    return []


def launch(query: str) -> dict:
    found = find(query, installed_apps())

    if not found:
        raise FileNotFoundError(f"Приложение «{query}» не найдено")

    safe = [app for app in found if is_safe(app)]

    if not safe:
        raise PermissionError(
            f"«{found[0]['Name']}» я не запускаю из соображений безопасности"
        )

    if len(safe) > 1:
        return {"choices": [app["Name"] for app in safe[:6]]}

    app = safe[0]
    app_id = app["AppID"]
    os.startfile(app_id if "://" in app_id else f"shell:AppsFolder\\{app_id}")

    return {"app": app["Name"], "source": "start_apps"}
