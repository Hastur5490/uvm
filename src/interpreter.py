"""CLI-интерпретатор УВМ (Вариант №3) — Этап 4 (память и АЛУ sgn)."""

import argparse
import sys
import xml.etree.ElementTree as element_tree
from pathlib import Path

ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

EXIT_SUCCESS = 0
EXIT_ERROR = 2
ZERO_VAL = 0
ONE_VAL = 1
NEG_ONE_VAL = -1
COMMAND_SIZE_BYTES = 4
MEMORY_SIZE = 4096
OPCODE_BITS = 7
OPCODE_MASK = 0x7F
RANGE_PARTS_COUNT = 2
RANGE_SEP = ":"

OP_LOAD_CONST = 21
OP_READ_MEM = 32
OP_WRITE_MEM = 122
OP_SGN = 55

FIELD_SPECS_BY_OPCODE: dict[int, tuple[int, bool]] = {
    OP_LOAD_CONST: (11, True),
    OP_READ_MEM: (16, False),
    OP_WRITE_MEM: (25, False),
    OP_SGN: (25, False),
}


class RuntimeUvmError(ValueError):
    """Исключение при ошибке декодирования или выполнения команды УВМ."""


def decode_command(word: int) -> tuple[int, int]:
    """Декодирование 32-битного машинного слова в пару полей (A, B)."""
    opcode = word & OPCODE_MASK
    if opcode not in FIELD_SPECS_BY_OPCODE:
        raise RuntimeUvmError(f"Неизвестный код операции: A={opcode}.")
    bit_width, is_signed = FIELD_SPECS_BY_OPCODE[opcode]
    mask = (1 << bit_width) - 1
    operand = (word >> OPCODE_BITS) & mask
    sign_bit = 1 << (bit_width - 1)
    if is_signed and (operand & sign_bit) != ZERO_VAL:
        operand -= 1 << bit_width
    return opcode, operand


def parse_address_range(range_text: str) -> tuple[int, int]:
    """Разбор строки диапазона адресов формата START:END."""
    parts = range_text.split(RANGE_SEP)
    if len(parts) != RANGE_PARTS_COUNT:
        raise RuntimeUvmError(
            f"Некорректный формат '{range_text}'. Ожидалось START:END."
        )
    start_str, end_str = parts[0].strip(), parts[1].strip()
    if not start_str.isdigit() or not end_str.isdigit():
        raise RuntimeUvmError(
            f"Границы диапазона '{range_text}' должны быть целыми числами."
        )
    start_addr = int(start_str)
    end_addr = int(end_str)
    if start_addr > end_addr or end_addr >= MEMORY_SIZE:
        raise RuntimeUvmError(
            f"Диапазон [{start_addr}:{end_addr}] выходит за пределы памяти."
        )
    return start_addr, end_addr


def compute_sgn(value: int) -> int:
    """Вычисление унарной операции знака sgn для целого числа."""
    if value > ZERO_VAL:
        return ONE_VAL
    if value < ZERO_VAL:
        return NEG_ONE_VAL
    return ZERO_VAL


def _check_memory_address(address: int) -> None:
    """Проверка попадания адреса в пределы объединённой памяти УВМ."""
    if address < ZERO_VAL or address >= MEMORY_SIZE:
        raise RuntimeUvmError(
            f"Обращение к недопустимому адресу памяти: {address}."
        )


def _load_program_to_memory(
    binary_data: bytes, memory: list[int]
) -> int:
    """Загрузка двоичного файла программы в начало объединённой памяти."""
    if len(binary_data) % COMMAND_SIZE_BYTES != ZERO_VAL:
        raise RuntimeUvmError(
            "Размер бинарного файла не кратен 4 байтам."
        )
    word_count = len(binary_data) // COMMAND_SIZE_BYTES
    if word_count > len(memory):
        raise RuntimeUvmError("Программа превышает объём памяти УВМ.")
    for idx in range(word_count):
        offset = idx * COMMAND_SIZE_BYTES
        chunk = binary_data[offset : offset + COMMAND_SIZE_BYTES]
        memory[idx] = int.from_bytes(chunk, byteorder="little")
    return word_count


def _execute_instruction(
    opcode: int, operand: int, accumulator: int, memory: list[int]
) -> int:
    """Выполнение одной декодированной инструкции УВМ."""
    if opcode == OP_LOAD_CONST:
        return operand
    if opcode == OP_READ_MEM:
        target_addr = accumulator + operand
        _check_memory_address(target_addr)
        return memory[target_addr]
    if opcode == OP_WRITE_MEM:
        _check_memory_address(operand)
        memory[operand] = accumulator
        return accumulator
    if opcode == OP_SGN:
        _check_memory_address(operand)
        memory[operand] = compute_sgn(accumulator)
        return accumulator
    raise RuntimeUvmError(f"Неподдерживаемый код операции: {opcode}.")


def run_uvm(binary_data: bytes) -> tuple[list[int], int]:
    """Основной цикл интерпретации программы из объединённой памяти УВМ."""
    memory = [ZERO_VAL] * MEMORY_SIZE
    program_len = _load_program_to_memory(binary_data, memory)
    accumulator = ZERO_VAL
    program_counter = ZERO_VAL

    while program_counter < program_len:
        word = memory[program_counter]
        opcode, operand = decode_command(word)
        accumulator = _execute_instruction(
            opcode, operand, accumulator, memory
        )
        program_counter += 1

    return memory, accumulator


def build_xml_dump(
    memory: list[int], start_addr: int, end_addr: int
) -> str:
    """Формирование XML-дампа выбранного диапазона адресов памяти УВМ."""
    root = element_tree.Element("memory")
    for addr in range(start_addr, end_addr + 1):
        cell = element_tree.SubElement(
            root, "cell", address=str(addr)
        )
        cell.text = str(memory[addr])
    element_tree.indent(root, space="  ")
    return element_tree.tostring(root, encoding="unicode") + "\n"


def create_parser() -> argparse.ArgumentParser:
    """Создание парсера аргументов командной строки интерпретатора."""
    parser = argparse.ArgumentParser(
        description="Интерпретатор учебной виртуальной машины (Вариант №3)."
    )
    parser.add_argument(
        "-i", "--input", required=True, help="Путь к бинарному файлу программы"
    )
    parser.add_argument(
        "-o", "--output", required=True, help="Путь к выходному XML-файлу дампа"
    )
    parser.add_argument(
        "-r",
        "--range",
        required=True,
        help="Диапазон адресов памяти для дампа в формате START:END",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Точка входа CLI-приложения интерпретатора."""
    parser = create_parser()
    try:
        args = parser.parse_args(argv)
        bin_path = Path(args.input)
        if not bin_path.is_file():
            raise FileNotFoundError(f"Бинарный файл не найден: {bin_path}")
        start_addr, end_addr = parse_address_range(args.range)
        binary_data = bin_path.read_bytes()
        memory, final_acc = run_uvm(binary_data)
        xml_text = build_xml_dump(memory, start_addr, end_addr)
        Path(args.output).write_text(xml_text, encoding="utf-8")
        return EXIT_SUCCESS
    except SystemExit as err:
        return int(err.code) if err.code is not None else EXIT_ERROR
    except (FileNotFoundError, RuntimeUvmError) as err:
        print(f"Ошибка интерпретации: {err}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
