"""CLI-ассемблер УВМ (Вариант №3) — формирование машинного кода."""

import argparse
import sys
from pathlib import Path

ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.yaml_reader import YamlFormatError, parse_uvm_yaml

EXIT_SUCCESS = 0
EXIT_ERROR = 2
MIN_UNSIGNED_VAL = 0
OPCODE_BITS = 7
OPCODE_MASK = 0x7F
OPERAND_MASK = 0x1FFFFFF
COMMAND_SIZE_BYTES = 4

OP_SPECS: dict[str, tuple[int, int, bool]] = {
    "load_const": (21, 11, True),
    "read_mem": (32, 16, False),
    "write_mem": (122, 25, False),
    "sgn": (55, 25, False),
}


class AssemblyError(ValueError):
    """Исключение при ошибке трансляции инструкции УВМ."""


def _get_field_bounds(bit_width: int, is_signed: bool) -> tuple[int, int]:
    """Вычисление допустимого диапазона значений для поля операнда B."""
    if is_signed:
        min_val = -(1 << (bit_width - 1))
        max_val = (1 << (bit_width - 1)) - 1
        return min_val, max_val
    return MIN_UNSIGNED_VAL, (1 << bit_width) - 1


def _validate_command(
    raw_cmd: dict[str, str | int], index: int
) -> tuple[int, int]:
    """Проверка полей инструкции и перевод в пару (A, B)."""
    op_name = raw_cmd.get("op")
    if not isinstance(op_name, str) or op_name not in OP_SPECS:
        raise AssemblyError(
            f"Команда №{index}: неизвестная операция '{op_name}'."
        )
    opcode, bit_width, is_signed = OP_SPECS[op_name]
    operand = raw_cmd.get("B")
    if not isinstance(operand, int) or isinstance(operand, bool):
        raise AssemblyError(
            f"Команда №{index} ({op_name}): поле B должно быть целым числом."
        )
    min_val, max_val = _get_field_bounds(bit_width, is_signed)
    if operand < min_val or operand > max_val:
        raise AssemblyError(
            f"Команда №{index} ({op_name}): B={operand} вне диапазона "
            f"[{min_val}..{max_val}]."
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


def encode_command(command: dict[str, int]) -> bytes:
    """Кодирование одной команды из промежуточного представления в 4 байта."""
    opcode = command["A"] & OPCODE_MASK
    operand = command["B"] & OPERAND_MASK
    word = opcode | (operand << OPCODE_BITS)
    return word.to_bytes(COMMAND_SIZE_BYTES, byteorder="little")


def translate_to_machine_code(ir_list: list[dict[str, int]]) -> bytes:
    """Трансляция списка промежуточных команд в двоичный машинный код."""
    chunks = [encode_command(cmd) for cmd in ir_list]
    return b"".join(chunks)


def format_bytes_output(binary_data: bytes) -> str:
    """Форматирование машинного кода побайтово в стиле спецификации УВМ."""
    lines: list[str] = []
    for offset in range(0, len(binary_data), COMMAND_SIZE_BYTES):
        chunk = binary_data[offset : offset + COMMAND_SIZE_BYTES]
        formatted = ", ".join(f"0x{byte:02X}" for byte in chunk)
        lines.append(formatted)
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
        help="Режим тестирования с выводом машинного кода в байтах",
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
        binary_data = translate_to_machine_code(ir_list)
        Path(args.output).write_bytes(binary_data)
        print(f"Число ассемблированных команд: {len(ir_list)}")
        if args.test_mode:
            print(format_bytes_output(binary_data))
        return EXIT_SUCCESS
    except SystemExit as err:
        return int(err.code) if err.code is not None else EXIT_ERROR
    except (FileNotFoundError, YamlFormatError, AssemblyError) as err:
        print(f"Ошибка ассемблирования: {err}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
