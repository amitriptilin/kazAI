import re

from actions import ACTION_SCHEMA


def validate_params(intent: str, params: dict) -> tuple[bool, str]:
    if intent not in ACTION_SCHEMA:
        return False, "Неизвестное действие"

    schema = ACTION_SCHEMA[intent]

    if not isinstance(params, dict):
        return False, "Параметры должны быть словарём"

    extra_params = set(params) - set(schema)

    if extra_params:
        return False, f"Лишние параметры: {extra_params}"

    missing_params = set(schema) - set(params)

    if missing_params:
        return False, f"Не хватает параметров: {missing_params}"

    for name, (expected_type, constraint) in schema.items():
        value = params[name]

        if type(value) is not expected_type:
            return False, f"Неверный тип параметра: {name}"

        if isinstance(constraint, str):
            if re.match(constraint, value) is None:
                return False, f"Недопустимое значение: {name}"

        elif isinstance(constraint, list):
            if value not in constraint:
                return False, f"Недопустимое значение: {name}"

        elif isinstance(constraint, tuple):
            min_value, max_value = constraint

            if not min_value <= value <= max_value:
                return False, f"Значение {name} вне допустимого диапазона"

    return True, "Параметры корректны"
