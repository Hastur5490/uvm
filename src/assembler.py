"""CLI-ассемблер УВМ (Вариант №3) — Этап 1 (промежуточное представление)."""

import argparse
import sys
from pathlib import Path

ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.yaml_reader import YamlFormatError, parse_uvm_yaml

EXIT_SUCCESS = 0
EXIT_ERROR = 2
MIN_FIELD_VAL = 0

OP_SPECS: dict[str, tuple[int, int]] = {
    "load_const": (21, 11),
    "read_mem": (32, 16),
    "write_mem": (122, 25),
    "sgn": (55, 25),
}


class AssemblyError(ValueError):
    """Исключение при ошибке трансляции инструкции УВМ."""


def _validate_command(
    raw_cmd: dict[str, str | int], index: int
) -> tuple[int, int]:
    """Проверка полей инструкции и перевод в пару (A, B)."""
    op_name = raw_cmd.get("op")
    if not isinstance(op_name, str) or op_name not in OP_SPECS:
        raise AssemblyError(
            f"Команда #{index}: неизвестная операция '{op_name}'."
        )
    opcode, bit_width = OP_SPECS[op_name]
    operand = raw_cmd.get("B")
    if not isinstance(operand, int) or isinstance(operand, bool):
        raise AssemblyError(
            f"Команда #{index} ({op_name}): поле B должно быть целым числом."
        )
    max_val = (1 << bit_width) - 1
    if operand < MIN_FIELD_VAL or operand > max_val:
        raise AssemblyError(
            f"Команда #{index} ({op_name}): B={operand} вне диапазона "
            f"[{MIN_FIELD_VAL}..{max_val}]."
        )
    return opcode, operand


def translate_to_ir(source_text: str) -> list[dict[str, int]]:
    """Трансляция текста программы на языке YAML во внутреннее представление."""
    raw_commands = parse_uvm_yaml(source_text)
    ir_list: list[dict[str, int]] = []
    for idx, raw_cmd in enumerate(raw_commands, start=1):
        opcode, operand = _validate_command(raw_cmd, idx)
        ir_list.append({"A": opcode, "B": operand})
    return ir_list


def format_ir_output(ir_list: list[dict[str, int]]) -> str:
    """Форматирование промежуточного представления в стиле спецификации."""
    lines: list[str] = []
    for item in ir_list:
        lines.append(f"(A={item['A']}, B={item['B']})")
    return "\n".join(lines)


def create_parser() -> argparse.ArgumentParser:
    """Создание парсера аргументов командной строки ассемблера."""
    parser = argparse.ArgumentParser(
        description="Ассемблер учебной виртуальной машины (Вариант №3)."
    )
    parser.add_argument(
        "-i", "--input", required=True, help="Путь к исходному YAML-файлу"
    )
    parser.add_argument(
        "-o", "--output", required=True, help="Путь к выходному бинарному файлу"
    )
    parser.add_argument(
        "-t",
        "--test-mode",
        action="store_true",
        default=False,
        help="Режим тестирования с выводом внутреннего представления",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Точка входа CLI-приложения ассемблера."""
    parser = create_parser()
    try:
        args = parser.parse_args(argv)
        src_path = Path(args.input)
        if not src_path.is_file():
            raise FileNotFoundError(f"Исходный файл не найден: {src_path}")
        source_text = src_path.read_text(encoding="utf-8")
        ir_list = translate_to_ir(source_text)
        Path(args.output).write_bytes(b"")
        if args.test_mode:
            print(format_ir_output(ir_list))
        return EXIT_SUCCESS
    except SystemExit as err:
        return int(err.code) if err.code is not None else EXIT_ERROR
    except (FileNotFoundError, YamlFormatError, AssemblyError) as err:
        print(f"Ошибка ассемблирования: {err}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
