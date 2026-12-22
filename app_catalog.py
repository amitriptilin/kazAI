import os
import re
import winreg

from pathlib import Path

START_MENU_PATHS = [
    Path(os.path.expandvars(
        r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"
    )),
    Path(os.path.expandvars(
        r"%ProgramData%\Microsoft\Windows\Start Menu\Programs"
    )),
]

APP_PATHS_KEY = (
    r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"
)

REGISTRY_ROOTS = [
    winreg.HKEY_CURRENT_USER,
    winreg.HKEY_LOCAL_MACHINE,
]

REGISTRY_VIEWS = [
    winreg.KEY_WOW64_64KEY,
    winreg.KEY_WOW64_32KEY,
]


def normalize_app_name(name: str) -> str:
    name = name.casefold().strip()
    name = re.sub(r"\.lnk$", "", name)
    name = re.sub(r"\.exe$", "", name)
    name = re.sub(r"\s+", " ", name)

    return name

APP_NAME_ALIASES = {
    "visual studio code": "code",
    "vs code": "code",
    "вс код": "code",
    "вскод": "code",
}

def normalize_search_query(query: str) -> str:
    normalized_query = normalize_app_name(query)

    return APP_NAME_ALIASES.get(
        normalized_query,
        normalized_query,
    )

def get_start_menu_apps() -> list[dict]:
    applications = []

    for start_menu_path in START_MENU_PATHS:

        if not start_menu_path.exists():
            continue

        for shortcut in start_menu_path.rglob("*.lnk"):
            applications.append({
                "name": shortcut.stem,
                "path": str(shortcut),
                "source": "start_menu",
                "launch_type": "shortcut",
            })

    return applications


def get_registry_apps() -> list[dict]:
    applications = []

    for root in REGISTRY_ROOTS:
        for view in REGISTRY_VIEWS:

            try:
                with winreg.OpenKey(
                        root,
                        APP_PATHS_KEY,
                        0,
                        winreg.KEY_READ | view,
                ) as parent_key:

                    index = 0

                    while True:
                        try:
                            executable_name = winreg.EnumKey(
                                parent_key,
                                index,
                            )
                            index += 1

                        except OSError:
                            break

                        if not executable_name.casefold().endswith(".exe"):
                            continue

                        try:
                            with winreg.OpenKey(
                                    parent_key,
                                    executable_name,
                            ) as app_key:

                                executable_path, _ = winreg.QueryValueEx(
                                    app_key,
                                    "",
                                )

                        except OSError:
                            continue

                        executable_path = os.path.expandvars(
                            str(executable_path).strip().strip('"')
                        )

                        if not os.path.isfile(executable_path):
                            continue

                        applications.append({
                            "name": Path(executable_name).stem,
                            "path": executable_path,
                            "source": "app_paths",
                            "launch_type": "executable",
                        })

            except OSError:
                continue

    return applications



def is_ignored_app(name: str) -> bool:
    """Отсекает справочные, установочные и служебные ярлыки."""

    normalized_name = normalize_app_name(name)

    ignored_exact = {
        "administrative tools",
        "help",
        "faq",
        "readme",
        "documentation",
        "homepage",
        "news",
        "uninstall",
        "деинсталлятор",
        "корзина",
    }

    ignored_prefixes = (
        "uninstall",
        "uninstaller",
        "деинсталлировать",
        "удалить",
        "деинсталляция",
    )

    ignored_keywords = (
        "help",
        "tutorial",
        "documentation",
        "manuals",
        "readme",
        "faq",
        "руководство",
        "справка",
        "документация",
        "новости",
    )

    if normalized_name in ignored_exact:
        return True

    if normalized_name.startswith(ignored_prefixes):
        return True

    return any(
        keyword in normalized_name
        for keyword in ignored_keywords
    )


def get_installed_apps() -> list[dict]:
    """Собирает очищенный каталог обнаруженных приложений."""

    applications = (
        get_start_menu_apps()
        + get_registry_apps()
    )

    unique_apps = {}

    for app in applications:

        if is_ignored_app(app["name"]):
            continue

        key = normalize_app_name(app["name"])

        existing_app = unique_apps.get(key)

        if existing_app is None:
            unique_apps[key] = app
            continue

        # Предпочитаем ярлык меню Пуск записи App Paths.
        if (
            existing_app["source"] == "app_paths"
            and app["source"] == "start_menu"
        ):
            unique_apps[key] = app

        # При одинаковом источнике предпочитаем более короткий путь.
        elif existing_app["source"] == app["source"]:
            if len(app["path"]) < len(existing_app["path"]):
                unique_apps[key] = app

    return sorted(
        unique_apps.values(),
        key=lambda app: app["name"].casefold(),
    )


def find_applications(query: str) -> list[dict]:
    normalized_query = normalize_search_query(query)

    if not normalized_query:
        return []

    applications = get_installed_apps()

    exact_matches = []
    partial_matches = []

    for app in applications:
        app_name = normalize_app_name(app["name"])

        if app_name == normalized_query:
            exact_matches.append(app)

        elif normalized_query in app_name:
            partial_matches.append(app)

    return exact_matches + partial_matches

def debug_vscode():
    for app in get_installed_apps():
        if any(
            word in app["name"].casefold()
            for word in ("code", "visual", "studio")
        ):
            print(app)

if __name__ == "__main__":

    tests = [
        "Visual Studio Code",
        "VS Code",
        "вс код",
        "code",
    ]

    for query in tests:
        matches = find_applications(query)

        print(f"\nПоиск: {query}")

        for app in matches:
            print(f"Найдено: {app['name']} | {app['path']}")

    debug_vscode()