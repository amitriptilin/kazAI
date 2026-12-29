from pipeline import process_command
from actions import execute_action


def format_system_info(data: dict) -> str:
    """Форматирует информацию о системе для пользователя."""

    cpu = data.get("cpu_percent", 0)
    ram_percent = data.get("ram_percent", 0)

    ram_used = data.get("ram_used_mb")
    ram_total = data.get("ram_total_mb")

    vram_free = data.get("vram_free_mb")
    vram_total = data.get("vram_total_mb")

    message = [
        "Состояние системы:",
        "",
        f"Процессор: {cpu:.1f}%",
    ]

    if ram_used is not None and ram_total is not None:
        message.append(
            f"Оперативная память: "
            f"{ram_used / 1024:.1f} / "
            f"{ram_total / 1024:.1f} ГБ "
            f"({ram_percent:.1f}%)"
        )

    if vram_free is not None and vram_total is not None:
        vram_used = vram_total - vram_free

        message.append(
            f"Видеопамять: "
            f"{vram_used / 1024:.1f} / "
            f"{vram_total / 1024:.1f} ГБ занято"
        )

        message.append(
            f"Свободно: {vram_free / 1024:.1f} ГБ"
        )
    else:
        message.append(
            "Видеопамять: информация недоступна"
        )

    return "\n".join(message)


def handle_command(text: str) -> dict:
    """
    Полный цикл обработки пользовательской команды:
    распознавание, проверка и выполнение.
    """

    pipeline_result = process_command(text)

    if pipeline_result["status"] != "READY":
        return pipeline_result

    intent = pipeline_result["intent"]
    params = pipeline_result.get("params", {})

    execution_result = execute_action(
        intent_id=intent,
        params=params,
    )

    message = execution_result["message"]

    if execution_result["status"] == "ok":
        data = execution_result.get("data") or {}
        message = "Готово."

        if intent == "window_control":
            done = {"close": "Попросил закрыться", "focus": "Переключаюсь на",
                    "minimize": "Свернул", "maximize": "Развернул",
                    "left": "Переместил влево", "right": "Переместил вправо"}
            message = f"{done[data['action']]}: {data['app']}."

        if intent == "open_app":
            message = f"Открываю: {data.get('app', 'приложение')}."

            if data.get("source") == "browser":
                message = (
                    "Приложение не нашёл, открываю Яндекс Музыку в браузере."
                )

    if intent == "system_info" and execution_result["status"] == "ok":
        message = format_system_info(
            execution_result.get("data") or {}
        )

    if (execution_result.get("data") or {}).get("choices"):
        return {"status": "CHOOSE", "intent": intent,
                "message": "Нашёл несколько. Что открыть?",
                "choices": execution_result["data"]["choices"]}

    return {
        "status": (
            "EXECUTED"
            if execution_result["status"] == "ok"
            else "EXECUTION_ERROR"
        ),
        "intent": intent,
        "params": params,
        "confidence": pipeline_result["confidence"],
        "margin": pipeline_result.get("margin"),
        "message": message,
        "execution": execution_result,
    }



if __name__ == "__main__":
    print("=" * 50)
    print("kazAI — EXECUTOR")
    print("Для выхода введи: exit")
    print("=" * 50)

    while True:
        user_text = input("\nТы: ").strip()

        if user_text.lower() == "exit":
            print("Завершение работы.")
            break

        result = handle_command(user_text)

        print("\nkazAI:")

        if result.get("intent") == "system_info" and result["status"] == "EXECUTED":
            print(result["message"])
        else:
            print(result)