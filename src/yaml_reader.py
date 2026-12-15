"""Минималистичный парсер подмножества YAML для программы УВМ."""

COMMAND_PREFIX = "- "
KEY_VAL_SEP = ":"
EMPTY_LEN = 0
COMMENT_CHAR = chr(35)


class YamlFormatError(ValueError):
    """Исключение при нарушении синтаксиса YAML-программы."""


def _strip_comment(line: str) -> str:
    """Удаление комментариев и хвостовых пробелов из строки."""
    if COMMENT_CHAR in line:
        line = line.split(COMMENT_CHAR, maxsplit=1)[EMPTY_LEN]
    return line.rstrip()


def _parse_kv_pair(text: str, line_num: int) -> tuple[str, str]:
    """Разбор пары ключ-значение из строки YAML."""
    if KEY_VAL_SEP not in text:
        raise YamlFormatError(
            f"Строка {line_num}: ожидалось двоеточие в '{text}'."
        )
    key, raw_val = text.split(KEY_VAL_SEP, maxsplit=1)
    clean_key = key.strip()
    if len(clean_key) == EMPTY_LEN:
        raise YamlFormatError(f"Строка {line_num}: пустой ключ.")
    return clean_key, raw_val.strip()


def _parse_scalar(raw_val: str, line_num: int) -> str | int:
    """Преобразование скалярного значения YAML в строку или целое число."""
    if len(raw_val) == EMPTY_LEN:
        raise YamlFormatError(f"Строка {line_num}: отсутствует значение.")
    if raw_val.lstrip("-").isdigit():
        return int(raw_val)
    return raw_val.strip("'\"")


def parse_uvm_yaml(text: str) -> list[dict[str, str | int]]:
    """Разбор YAML-текста программы в список словарей команд."""
    commands: list[dict[str, str | int]] = []
    current: dict[str, str | int] | None = None

    for line_num, raw_line in enumerate(text.splitlines(), start=1):
        cleaned = _strip_comment(raw_line)
        stripped = cleaned.strip()
        if len(stripped) == EMPTY_LEN or stripped == "program:":
            continue
        if stripped.startswith(COMMAND_PREFIX):
            if current is not None:
                commands.append(current)
            current = {}
            rest = stripped[len(COMMAND_PREFIX) :].strip()
            if len(rest) > EMPTY_LEN:
                key, val = _parse_kv_pair(rest, line_num)
                current[key] = _parse_scalar(val, line_num)
        elif current is not None:
            key, val = _parse_kv_pair(stripped, line_num)
            current[key] = _parse_scalar(val, line_num)
        else:
            raise YamlFormatError(
                f"Строка {line_num}: неожиданный элемент '{stripped}'."
            )

    if current is not None:
        commands.append(current)
    return commands
