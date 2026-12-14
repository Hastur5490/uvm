"""Модульные тесты Этапа 3 интерпретатора УВМ (Вариант №3)."""

import tempfile
import unittest
import xml.etree.ElementTree as element_tree
from pathlib import Path

from src.assembler import translate_to_ir, translate_to_machine_code
from src.interpreter import (
    EXIT_ERROR,
    EXIT_SUCCESS,
    RuntimeUvmError,
    build_xml_dump,
    decode_command,
    main,
    parse_address_range,
    run_uvm,
)

EXPECTED_ARRAY = [101, 202, 303, 404, 505]
SRC_BASE_ADDR = 30
DST_BASE_ADDR = 40
FIRST_WORD_SPEC = 0x0000F695


class TestInterpreterStage3(unittest.TestCase):
    """Проверка модели памяти, базовых команд и XML-дампа УВМ."""

    def test_decode_spec_commands(self) -> None:
        """Проверка декодирования машинных слов в поля (A, B)."""
        self.assertEqual(decode_command(FIRST_WORD_SPEC), (21, 493))
        self.assertEqual(decode_command(0x0000C3A0), (32, 391))
        self.assertEqual(decode_command(0x00009C7A), (122, 312))

    def test_unified_memory_and_copy_array_program(self) -> None:
        """Проверка загрузки программы в память и копирования массива."""
        yaml_src = Path("programs/copy_array.yaml").read_text(encoding="utf-8")
        ir = translate_to_ir(yaml_src)
        binary_data = translate_to_machine_code(ir)
        memory, _ = run_uvm(binary_data)

        first_word = int.from_bytes(binary_data[:4], "little")
        self.assertEqual(memory[0], first_word)
        copied = [memory[DST_BASE_ADDR + i] for i in range(len(EXPECTED_ARRAY))]
        source = [memory[SRC_BASE_ADDR + i] for i in range(len(EXPECTED_ARRAY))]
        self.assertEqual(source, EXPECTED_ARRAY)
        self.assertEqual(copied, EXPECTED_ARRAY)

    def test_xml_dump_generation(self) -> None:
        """Проверка формирования валидного XML-дампа памяти."""
        mem = [0] * 40
        mem[5] = 777
        mem[6] = 888
        xml_str = build_xml_dump(mem, 5, 6)
        root = element_tree.fromstring(xml_str)
        self.assertEqual(root.tag, "memory")
        cells = root.findall("cell")
        self.assertEqual(len(cells), 2)
        self.assertEqual(cells[0].attrib["address"], "5")
        self.assertEqual(cells[0].text, "777")
        self.assertEqual(cells[1].attrib["address"], "6")
        self.assertEqual(cells[1].text, "888")

    def test_invalid_range_and_out_of_bounds_memory(self) -> None:
        """Проверка ошибок парсинга диапазона и выхода за пределы памяти."""
        with self.assertRaises(RuntimeUvmError):
            parse_address_range("50:10")
        with self.assertRaises(RuntimeUvmError):
            parse_address_range("abc")

        bad_yaml = (
            "program:\n  - op: load_const\n    B: 100\n"
            "  - op: write_mem\n    B: 9999\n"
        )
        bad_prog = translate_to_machine_code(translate_to_ir(bad_yaml))
        with self.assertRaises(RuntimeUvmError):
            run_uvm(bad_prog)

    def test_cli_end_to_end_copy_array(self) -> None:
        """Проверка сквозного запуска ассемблера и интерпретатора через CLI."""
        yaml_src = Path("programs/copy_array.yaml").read_text(encoding="utf-8")
        binary_data = translate_to_machine_code(translate_to_ir(yaml_src))
        with tempfile.TemporaryDirectory() as tmp_dir:
            bin_file = Path(tmp_dir) / "copy.bin"
            xml_file = Path(tmp_dir) / "dump.xml"
            bin_file.write_bytes(binary_data)

            code = main(
                ["-i", str(bin_file), "-o", str(xml_file), "-r", "40:44"]
            )
            self.assertEqual(code, EXIT_SUCCESS)
            root = element_tree.fromstring(xml_file.read_text(encoding="utf-8"))
            values = [int(cell.text or "0") for cell in root.findall("cell")]
            self.assertEqual(values, EXPECTED_ARRAY)

    def test_cli_missing_binary_file(self) -> None:
        """Проверка кода возврата CLI при отсутствии бинарного файла."""
        code = main(["-i", "absent.bin", "-o", "dump.xml", "-r", "0:5"])
        self.assertEqual(code, EXIT_ERROR)


if __name__ == "__main__":
    unittest.main()
