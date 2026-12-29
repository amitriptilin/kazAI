import ctypes
import json
import logging
import os
import re
import shutil
import subprocess
import time
import uuid
import webbrowser
import winreg


from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from urllib.parse import urlparse
from typing import TypeAlias
from app_catalog import (
    find_applications,
    normalize_app_name,
    normalize_search_query,
)

Constraint: TypeAlias = str | list[str] | tuple[int, int] | None

ParameterSchema: TypeAlias = tuple[type, Constraint]

# ============================================================
# PATHS AND CONSTANTS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

LOG_DIR = BASE_DIR / "logs"
SCREENSHOTS_DIR = BASE_DIR / "screenshots"

LOG_DIR.mkdir(parents=True, exist_ok=True)
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "actions_audit.log"

LOG_MAX_BYTES = 5 * 1024 * 1024
LOG_BACKUP_COUNT = 3

DEBUG = os.environ.get("DEBUG", "").strip() == "1"


# ============================================================
# LOGGING
# ============================================================

logger = logging.getLogger("kazAI.actions")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )

    file_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(file_handler)


def write_audit_log(
    intent_id: str,
    params: dict,
    status: str,
    elapsed_ms: float,
    message: str,
) -> None:

    timestamp = datetime.now().astimezone().isoformat(
        timespec="milliseconds"
    )

    try:
        params_json = json.dumps(
            params,
            ensure_ascii=False,
            default=str,
        )
    except (TypeError, ValueError):
        params_json = "{}"

    log_message = (
        f"{timestamp} | "
        f"{intent_id} | "
        f"{params_json} | "
        f"{status} | "
        f"{elapsed_ms:.2f} ms | "
        f"{message}"
    )

    logger.info(log_message)


# ============================================================
# WINDOWS DPI AWARENESS
# ============================================================


try:
    shcore = ctypes.WinDLL("shcore")

    set_process_dpi_awareness = (
        shcore.SetProcessDpiAwareness
    )

    set_process_dpi_awareness.argtypes = [
        ctypes.c_int,
    ]

    set_process_dpi_awareness.restype = ctypes.c_long

    set_process_dpi_awareness(2)

except (OSError, AttributeError):
    pass


# ============================================================
# NVIDIA NVML INITIALIZATION
# ============================================================


try:
    import pynvml

    pynvml.nvmlInit()
    NVML_AVAILABLE = True

except Exception as nvml_init_error:
    pynvml = None
    NVML_AVAILABLE = False

    logger.warning(
        "NVML initialization failed: %s",
        nvml_init_error,
    )


# ============================================================
# ACTION SCHEMA
# ============================================================


ACTION_SCHEMA: dict[str, dict[str, ParameterSchema]] = {
    "open_browser": {
        "url": (str, r"^https?://"),
    },

    "open_app": {
        "app_name": (str, None),
    },

    "set_volume": {
        "level": (int, (0, 100)),
    },

    "mute_volume": {
        "mute": (bool, None),
    },

    "media_control": {
        "command": (
            str,
            [
                "play_pause",
                "next",
                "prev",
            ],
        ),
    },

    "take_screenshot": {},

    "lock_pc": {},

    "system_info": {},
}


ACTION_DEFAULTS = {
    "open_browser": {
        "url": "https://ya.ru",
    },

    "set_volume": {
        "level": 50,
    },

    "mute_volume": {
        "mute": True,
    },

    "media_control": {
        "command": "play_pause",
    },
}


# ============================================================
# APPLICATION WHITELIST
# ============================================================


APP_WHITELIST = {
    "notepad": [
        "notepad.exe",
    ],

    "calc": [
        "calc.exe",
    ],

    "explorer": [
        "explorer.exe",
    ],

    "vscode": [
        shutil.which("code")
        or r"C:\Program Files\Microsoft VS Code\Code.exe",
    ],

    "telegram": [
        os.path.expandvars(
            r"%APPDATA%\Telegram Desktop\Telegram.exe"
        ),
    ],

    "discord": [
        os.path.expandvars(
            r"%LOCALAPPDATA%\Discord\Update.exe"
        ),
        "--processStart",
        "Discord.exe",
    ],

    "steam": [
        os.path.expandvars(
            r"%ProgramFiles(x86)%\Steam\steam.exe"
        ),
    ],
}


def find_app_in_registry(app_name: str) -> str | None:
    """
    Ищет установленное приложение в реестре Windows.
    Возвращает путь к EXE или None.
    """

    registry_names = {
        "telegram": ("Telegram", "Telegram Desktop"),
        "discord": ("Discord",),
        "vscode": ("Visual Studio Code",),
        "steam": ("Steam",),
    }

    executable_names = {
        "telegram": "Telegram.exe",
        "discord": "Discord.exe",
        "vscode": "Code.exe",
        "steam": "Steam.exe",
    }

    if app_name not in registry_names:
        return None

    executable_name = executable_names[app_name]

    registry_roots = (
        winreg.HKEY_CURRENT_USER,
        winreg.HKEY_LOCAL_MACHINE,
    )

    registry_views = (
        winreg.KEY_WOW64_64KEY,
        winreg.KEY_WOW64_32KEY,
    )

    for root in registry_roots:
        for view in registry_views:
            try:
                key = winreg.OpenKey(
                    root,
                    rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{executable_name}",
                    0,
                    winreg.KEY_READ | view,
                )

                with key:
                    executable_path, _ = winreg.QueryValueEx(
                        key,
                        "",
                    )

                executable_path = os.path.expandvars(
                    executable_path.strip('"')
                )

                if os.path.isfile(executable_path):
                    return executable_path

            except OSError:
                continue

    uninstall_key = (
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    )

    for root in registry_roots:
        for view in registry_views:
            try:
                parent_key = winreg.OpenKey(
                    root,
                    uninstall_key,
                    0,
                    winreg.KEY_READ | view,
                )
            except OSError:
                continue

            with parent_key:
                index = 0

                while True:
                    try:
                        subkey_name = winreg.EnumKey(
                            parent_key,
                            index,
                        )
                        index += 1
                    except OSError:
                        break

                    try:
                        with winreg.OpenKey(
                            parent_key,
                            subkey_name,
                        ) as app_key:

                            display_name, _ = winreg.QueryValueEx(
                                app_key,
                                "DisplayName",
                            )

                            if not any(
                                name.casefold() in display_name.casefold()
                                for name in registry_names[app_name]
                            ):
                                continue

                            for value_name in (
                                "DisplayIcon",
                                "InstallLocation",
                            ):
                                try:
                                    value, _ = winreg.QueryValueEx(
                                        app_key,
                                        value_name,
                                    )
                                except OSError:
                                    continue

                                value = os.path.expandvars(
                                    str(value).strip()
                                )

                                if value_name == "DisplayIcon":
                                    match = re.search(
                                        r'"([^"]+\.exe)"|([^,]+\.exe)',
                                        value,
                                        re.IGNORECASE,
                                    )

                                    if match:
                                        value = (
                                            match.group(1)
                                            or match.group(2)
                                        )

                                else:
                                    value = os.path.join(
                                        value,
                                        executable_name,
                                    )

                                if os.path.isfile(value):
                                    return value

                    except OSError:
                        continue

    return None


# ============================================================
# ACTION 1: OPEN BROWSER
# ============================================================

def open_browser(url: str = "https://ya.ru") -> dict:

    if not isinstance(url, str):
        raise ValueError("URL должен быть строкой")

    if not 8 <= len(url) <= 2048:
        raise ValueError("Недопустимая длина URL")

    parsed = urlparse(url)

    if parsed.scheme.lower() not in {"http", "https"}:
        raise ValueError("Разрешены только HTTP и HTTPS")

    if not parsed.hostname:
        raise ValueError("В URL отсутствует имя хоста")

    if not re.match(r"^https?://", url, flags=re.IGNORECASE):
        raise ValueError("Недопустимый формат URL")

    if not webbrowser.open(url, new=2):
        raise RuntimeError("Не удалось открыть браузер")

    return {
        "url": url,
    }


# ============================================================
# ACTION 2: OPEN APPLICATION
# ============================================================



YANDEX_MUSIC_NAMES = ("яндекс музыка", "яндекс.музыка", "yandex music")
YANDEX_MUSIC_URL = "https://music.yandex.ru"


def find_store_app(names: tuple) -> str | None:
    """Приложения из Microsoft Store не имеют .lnk, ищем их AppID."""
    script = (
        "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
        "Get-StartApps | ConvertTo-Json -Compress"
    )
    try:
        output = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True, encoding="utf-8", timeout=10, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
        apps = json.loads(output)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None

    for app in apps if isinstance(apps, list) else [apps]:
        if app["Name"].casefold() in names:
            return app["AppID"]

    return None


def open_yandex_music() -> dict:
    """Приложение на компьютере, а если его нет, то сайт."""
    for name in YANDEX_MUSIC_NAMES:
        for app in find_applications(name):
            if normalize_app_name(app["name"]) == name:
                os.startfile(app["path"])
                return {"app": "Яндекс Музыка", "source": app["source"]}

    app_id = find_store_app(YANDEX_MUSIC_NAMES)

    if app_id:
        os.startfile(f"shell:AppsFolder\\{app_id}")
        return {"app": "Яндекс Музыка", "source": "store"}

    open_browser(YANDEX_MUSIC_URL)
    return {"app": "Яндекс Музыка", "source": "browser"}


def open_app(app_name: str) -> dict:
    app_name = app_name.strip()

    if app_name == "yandex_music":
        return open_yandex_music()

    if not app_name:
        raise ValueError("Не указано название приложения")

    matches = find_applications(app_name)

    if not matches:
        raise FileNotFoundError(
            f"Приложение «{app_name}» не найдено"
        )

    # Принимаем только точное совпадение названия.
    normalized_query = normalize_search_query(app_name)

    exact_matches = [
        app
        for app in matches
        if normalize_app_name(app["name"]) == normalized_query
    ]

    if len(exact_matches) == 0:
        raise FileNotFoundError(
            f"Приложение «{app_name}» не найдено. "
            "Попробуй указать полное название."
        )

    if len(exact_matches) > 1:
        raise ValueError(
            f"Найдено несколько приложений с названием «{app_name}»"
        )

    app = exact_matches[0]
    app_path = app["path"]

    if not os.path.exists(app_path):
        raise FileNotFoundError(
            f"Файл приложения не найден: {app_path}"
        )

    if app["launch_type"] == "shortcut":
        os.startfile(app_path)
        process_id = None

    elif app["launch_type"] == "executable":
        process = subprocess.Popen(
            [app_path],
            creationflags=getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0,
            ),
        )
        process_id = process.pid

    else:
        raise ValueError(
            f"Неизвестный тип запуска: {app['launch_type']}"
        )

    return {
        "app": app["name"],
        "path": app_path,
        "source": app["source"],
        "pid": process_id,
    }



# ============================================================
# AUDIO HELPER
# ============================================================

def get_audio_endpoint():

    from pycaw.pycaw import AudioUtilities

    speakers = AudioUtilities.GetSpeakers()

    return speakers.EndpointVolume


# ============================================================
# ACTION 3: SET VOLUME
# ============================================================

def set_volume(level: int) -> dict:

    import comtypes

    if type(level) is not int:
        raise ValueError("Уровень громкости должен быть целым числом")

    level = max(0, min(level, 100))

    comtypes.CoInitialize()

    try:
        endpoint = get_audio_endpoint()

        scalar_level = level / 100.0

        endpoint.SetMasterVolumeLevelScalar(
            scalar_level,
            None,
        )

    finally:
        comtypes.CoUninitialize()

    return {
        "level": level,
    }


# ============================================================
# ACTION 4: MUTE VOLUME
# ============================================================

def mute_volume(mute: bool = True) -> dict:

    import comtypes

    if type(mute) is not bool:
        raise ValueError("Параметр mute должен быть bool")

    comtypes.CoInitialize()

    try:
        endpoint = get_audio_endpoint()

        endpoint.SetMute(
            mute,
            None,
        )

    finally:
        comtypes.CoUninitialize()

    return {
        "muted": mute,
    }


# ============================================================
# ACTION 5: MEDIA CONTROL
# ============================================================

def media_control(command: str) -> dict:

    if command not in {
        "play_pause",
        "next",
        "prev",
    }:
        raise ValueError("Неизвестная мультимедийная команда")

    virtual_keys = {
        "play_pause": 0xB3,
        "next": 0xB0,
        "prev": 0xB1,
    }

    vk_code = virtual_keys[command]

    user32 = ctypes.WinDLL("user32")

    keybd_event = getattr(
        user32,
        "keybd_event",
    )

    keybd_event.argtypes = [
        ctypes.c_ubyte,
        ctypes.c_ubyte,
        ctypes.c_ulong,
        ctypes.c_size_t,
    ]

    keybd_event.restype = None

    KEYEVENTF_EXTENDEDKEY = 0x0001
    KEYEVENTF_KEYUP = 0x0002

    keybd_event(
        vk_code,
        0,
        KEYEVENTF_EXTENDEDKEY,
        0,
    )

    keybd_event(
        vk_code,
        0,
        KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP,
        0,
    )

    return {
        "command": command,
    }


# ============================================================
# ACTION 6: TAKE SCREENSHOT
# ============================================================

def take_screenshot() -> dict:

    from mss import MSS
    import mss.tools

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    unique_id = uuid.uuid4().hex[:8]

    filename = (
        f"screenshot_{timestamp}_{unique_id}.png"
    )

    screenshot_path = SCREENSHOTS_DIR / filename

    with MSS() as screenshot_tool:


        monitor = screenshot_tool.monitors[0]

        image = screenshot_tool.grab(monitor)

        mss.tools.to_png(
            image.rgb,
            image.size,
            output=str(screenshot_path),
        )

    return {
        "path": str(screenshot_path.resolve()),
        "w": image.width,
        "h": image.height,
    }


# ============================================================
# ACTION 7: LOCK PC
# ============================================================


def lock_pc() -> dict:

    user32 = ctypes.WinDLL("user32")

    lock_workstation = getattr(
        user32,
        "LockWorkStation",
    )

    lock_workstation.argtypes = []
    lock_workstation.restype = ctypes.c_bool

    result = lock_workstation()

    if not result:
        raise ctypes.WinError()

    return {
        "locked": True,
    }


# ============================================================
# ACTION 8: SYSTEM INFO
# ============================================================

def system_info() -> dict:

    import psutil

    cpu_percent = psutil.cpu_percent(
        interval=0.1,
    )

    memory = psutil.virtual_memory()

    ram_used_mb = memory.used / (1024 ** 2)
    ram_total_mb = memory.total / (1024 ** 2)

    vram_free_mb = None
    vram_total_mb = None

    if NVML_AVAILABLE and pynvml is not None:

        try:
            device = pynvml.nvmlDeviceGetHandleByIndex(0)

            gpu_memory = pynvml.nvmlDeviceGetMemoryInfo(
                device
            )

            vram_free_mb = round(
                gpu_memory.free / (1024 ** 2),
                2,
            )

            vram_total_mb = round(
                gpu_memory.total / (1024 ** 2),
                2,
            )

        except Exception as error:
            logger.warning(
                "NVML query failed: %s",
                error,
            )

    return {
        "cpu_percent": cpu_percent,
        "ram_percent": memory.percent,
        "ram_used_mb": round(ram_used_mb, 2),
        "ram_total_mb": round(ram_total_mb, 2),
        "vram_free_mb": vram_free_mb,
        "vram_total_mb": vram_total_mb,
    }


# ============================================================
# ACTION REGISTRY
# ============================================================

ACTION_REGISTRY = {
    "open_browser": open_browser,
    "open_app": open_app,
    "set_volume": set_volume,
    "mute_volume": mute_volume,
    "media_control": media_control,
    "take_screenshot": take_screenshot,
    "lock_pc": lock_pc,
    "system_info": system_info,
}


# ============================================================
# PARAMETER VALIDATION
# ============================================================


def validate_params(
    intent_id: str,
    params: dict,
) -> dict:

    if not isinstance(params, dict):
        raise ValueError("params должен быть словарём")

    schema = ACTION_SCHEMA[intent_id]

    defaults = ACTION_DEFAULTS.get(
        intent_id,
        {},
    )

    unexpected_keys = set(params) - set(schema)

    if unexpected_keys:
        raise ValueError(
            f"unexpected params: {sorted(unexpected_keys)}"
        )

    validated = {}

    for parameter_name, parameter_schema in schema.items():

        expected_type = parameter_schema[0]
        constraint = parameter_schema[1]

        if parameter_name in params:
            value = params[parameter_name]

        elif parameter_name in defaults:
            value = defaults[parameter_name]

        else:
            raise ValueError(
                f"missing required parameter: {parameter_name}"
            )

        if type(value) is not expected_type:
            raise ValueError(
                f"invalid type for {parameter_name}"
            )

        if isinstance(constraint, tuple):

            minimum = constraint[0]
            maximum = constraint[1]

            value = max(
                minimum,
                min(value, maximum),
            )

        elif isinstance(constraint, str):

            if not re.match(
                constraint,
                value,
                flags=re.IGNORECASE,
            ):
                raise ValueError(
                    f"invalid value for {parameter_name}"
                )

        elif isinstance(constraint, list):

            if value not in constraint:
                raise ValueError(
                    f"invalid value for {parameter_name}"
                )

        validated[parameter_name] = value

    return validated



# ============================================================
# ACTION DISPATCHER
# ============================================================

def execute_action(
    intent_id: str,
    params: dict | None = None,
) -> dict:

    start_time = time.perf_counter()

    if params is None:
        params = {}

    if not isinstance(params, dict):
        params_for_log = {
            "invalid_params_type": type(params).__name__,
        }
    else:
        params_for_log = params.copy()

    def make_result(
        status: str,
        message: str,
        data: dict | None,
    ) -> dict:

        elapsed_ms = (
            time.perf_counter() - start_time
        ) * 1000

        write_audit_log(
            intent_id=str(intent_id),
            params=params_for_log,
            status=status,
            elapsed_ms=elapsed_ms,
            message=message,
        )

        return {
            "status": status,
            "message": message,
            "data": data,
        }


    if intent_id not in ACTION_REGISTRY:

        return make_result(
            status="error",
            message="unknown intent",
            data=None,
        )

    try:

        validated_params = validate_params(
            intent_id,
            params,
        )

        action_function = ACTION_REGISTRY[intent_id]

        result_data = action_function(
            **validated_params
        )

        return make_result(
            status="ok",
            message=f"{intent_id} completed successfully",
            data=result_data,
        )

    except Exception as error:

        if DEBUG:
            logger.exception(
                "Action execution failed: %s",
                intent_id,
            )
        else:
            logger.error(
                "Action execution failed: %s: %s",
                intent_id,
                error,
            )

        return make_result(
            status="error",
            message=str(error),
            data=None,
        )