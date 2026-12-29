"""Управление окнами через Win32. Процессы не убиваются: только WM_CLOSE."""
import ctypes
import os
from ctypes import wintypes
from difflib import SequenceMatcher

import psutil

from app_launcher import ALIASES, TRANSLIT, normalize

ACTIONS = ["close", "focus", "minimize", "maximize", "left", "right"]
# Имена процессов, не совпадающие с названием приложения
PROCESS_NAMES = {
    "vscode": "code", "вс код": "code", "vs code": "code",
    "visual studio code": "code", "хром": "chrome", "google chrome": "chrome",
    "блокнот": "notepad", "проводник": "explorer", "стим": "steamwebhelper",
    "steam": "steamwebhelper", "телегу": "telegram", "тг": "telegram",
    "дс": "discord", "calc": "calculatorapp",
}


def list_windows() -> list[dict]:
    """Видимые окна в порядке от верхнего к нижнему."""
    user32 = ctypes.windll.user32
    windows = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        length = user32.GetWindowTextLengthW(hwnd)
        if not user32.IsWindowVisible(hwnd) or not length:
            return True
        title = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title, length + 1)
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        try:
            exe = psutil.Process(pid.value).name()
        except psutil.Error:
            return True
        if pid.value != os.getpid() and title.value != "Program Manager":
            windows.append({"hwnd": hwnd, "title": title.value,
                            "exe": os.path.splitext(exe)[0]})
        return True

    user32.EnumWindows(visit, 0)
    return windows


def match(target: str, windows: list[dict]) -> list[dict]:
    """Сначала по имени процесса, потом по названию в конце заголовка."""
    target = normalize(target)
    names = {target, *ALIASES.get(target, ())}
    if target in PROCESS_NAMES:
        names.add(PROCESS_NAMES[target])
    names = {normalize(n) for n in names}
    names |= {n.translate(TRANSLIT) for n in names}

    levels = (
        lambda w: normalize(w["exe"]) in names,
        lambda w: any(len(n) >= 5 and SequenceMatcher(
            None, normalize(w["exe"]), n).ratio() >= 0.8 for n in names),
        lambda w: any(normalize(w["title"].split(" - ")[-1]) == n
                      or normalize(w["title"]) == n for n in names),
    )
    for level in levels:
        found = [w for w in windows if level(w)]
        if found:
            return found
    return []


def control(action: str, target: str) -> dict:
    user32 = ctypes.windll.user32
    windows = list_windows()
    everything = action == "minimize" and target in ("все", "все окна")
    found = windows if everything else match(target, windows)

    if not found:
        raise LookupError(f"Не вижу открытого окна «{target}»")

    if action == "close":
        for window in found:
            user32.PostMessageW(window["hwnd"], 0x0010, 0, 0)  # WM_CLOSE
    elif action == "minimize":
        for window in found:
            user32.ShowWindow(window["hwnd"], 6)
    else:
        hwnd = found[0]["hwnd"]
        if user32.IsIconic(hwnd) or action in ("left", "right"):
            user32.ShowWindow(hwnd, 9)  # восстановить
        if action == "maximize":
            user32.ShowWindow(hwnd, 3)
        elif action in ("left", "right"):
            area = wintypes.RECT()
            user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(area), 0)
            half = (area.right - area.left) // 2
            x = area.left + (half if action == "right" else 0)
            user32.SetWindowPos(hwnd, 0, x, area.top, half,
                                area.bottom - area.top, 0x0004)
        user32.SetForegroundWindow(hwnd)

    return {"action": action, "app": "все окна" if everything else target}
