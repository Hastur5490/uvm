"""Модульные тесты Этапов 1-4 ассемблера и интерпретатора УВМ (Вариант №3)."""

import tempfile
import unittest
import xml.etree.ElementTree as element_tree
from pathlib import Path

from src.assembler import (
    AssemblyError,
    translate_to_ir,
    translate_to_machine_code,
)
from src.interpreter import (
    EXIT_ERROR,
    EXIT_SUCCESS,
    RuntimeUvmError,
    build_xml_dump,
    compute_sgn,
    decode_command,
    main,
    parse_address_range,
    run_uvm,
)

EXPECTED_COPY_ARRAY = [101, 202, 303, 404, 505]
EXPECTED_SGN_RESULTS = [1, 0, -1, -1]
COPY_DST_ADDR = 40
SGN_DUMP_START = 20
FIRST_WORD_SPEC = 0x0000F695
FOURTH_WORD_SPEC = 0x000042B7


class TestUvmStage4(unittest.TestCase):
    """Проверка ассемблера, памяти, операции sgn() и XML-дампа УВМ."""

    def test_specification_encoding_and_decoding(self) -> None:
        """Проверка кодирования и декодирования всех команд спецификации."""
        yaml_src = Path("programs/spec_test.yaml").read_text(encoding="utf-8")
        binary_data = translate_to_machine_code(translate_to_ir(yaml_src))
        expected = bytes(
            [
                0x95, 0xF6, 0x00, 0x00,
                0xA0, 0xC3, 0x00, 0x00,
                0x7A, 0x9C, 0x00, 0x00,
                0xB7, 0x42, 0x00, 0x00,
            ]
        )
        self.assertEqual(binary_data, expected)
        self.assertEqual(decode_command(FIRST_WORD_SPEC), (21, 493))
        self.assertEqual(decode_command(FOURTH_WORD_SPEC), (55, 133))

    def test_sgn_alu_function_and_signed_const(self) -> None:
        """Проверка операции sgn() для положительных, нуля и отрицательных."""
        self.assertEqual(compute_sgn(150), 1)
        self.assertEqual(compute_sgn(0), 0)
        self.assertEqual(compute_sgn(-77), -1)

        program_yaml = (
            "program:\n  - op: load_const\n    B: -25\n"
            "  - op: sgn\n    B: 10\n"
        )
        binary_data = translate_to_machine_code(translate_to_ir(program_yaml))
        memory, acc = run_uvm(binary_data)
        self.assertEqual(acc, -25)
        self.assertEqual(memory[10], -1)

    def test_sgn_program_end_to_end_xml(self) -> None:
        """Проверка тестовой программы sgn_test.yaml и выгрузки XML-дампа."""
        yaml_src = Path("programs/sgn_test.yaml").read_text(encoding="utf-8")
        binary_data = translate_to_machine_code(translate_to_ir(yaml_src))
        with tempfile.TemporaryDirectory() as tmp_dir:
            bin_file = Path(tmp_dir) / "sgn.bin"
            xml_file = Path(tmp_dir) / "dump.xml"
            bin_file.write_bytes(binary_data)

            code = main(
                ["-i", str(bin_file), "-o", str(xml_file), "-r", "20:23"]
            )
            self.assertEqual(code, EXIT_SUCCESS)
            root = element_tree.fromstring(xml_file.read_text(encoding="utf-8"))
            values = [int(cell.text or "0") for cell in root.findall("cell")]
            self.assertEqual(values, EXPECTED_SGN_RESULTS)

    def test_copy_array_stage3_compatibility(self) -> None:
        """Проверка сохранения работоспособности копирования массива Этапа 3."""
        yaml_src = Path("programs/copy_array.yaml").read_text(encoding="utf-8")
        binary_data = translate_to_machine_code(translate_to_ir(yaml_src))
        memory, final_acc = run_uvm(binary_data)
        copied = [
            memory[COPY_DST_ADDR + idx]
            for idx in range(len(EXPECTED_COPY_ARRAY))
        ]
        self.assertEqual(copied, EXPECTED_COPY_ARRAY)

    def test_xml_dump_and_error_handling(self) -> None:
        """Проверка генерации XML и обработки некорректных данных."""
        mem = [0] * 30
        mem[SGN_DUMP_START] = -1
        root = element_tree.fromstring(build_xml_dump(mem, 20, 20))
        self.assertEqual(root.findall("cell")[0].text, "-1")

        with self.assertRaises(AssemblyError):
            translate_to_ir("program:\n  - op: load_const\n    B: 5000\n")
        with self.assertRaises(RuntimeUvmError):
            parse_address_range("30:10")
        self.assertEqual(
            main(["-i", "missing.bin", "-o", "dump.xml", "-r", "0:2"]),
            EXIT_ERROR,
        )


if __name__ == "__main__":
    unittest.main()
