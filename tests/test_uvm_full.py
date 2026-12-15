"""Комплексные модульные тесты Этапов 1-5 УВМ (Вариант №3)."""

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

EXPECTED_VECTOR_SGN = [-1, 0, 1, -1, 1, 0]
EXPECTED_SENSORS_SGN = [-1, 1, 0, -1]
EXPECTED_BOUNDARIES_SGN = [-1, 0, 1]
EXPECTED_COPY_ARRAY = [101, 202, 303, 404, 505]
FIRST_WORD_SPEC = 0x0000F695
FOURTH_WORD_SPEC = 0x000042B7


def _run_yaml_dump(yaml_file: str, mem_range: str) -> list[int]:
    """Вспомогательный прогон YAML-программы с чтением XML-дампа."""
    yaml_src = Path(yaml_file).read_text(encoding="utf-8")
    binary_data = translate_to_machine_code(translate_to_ir(yaml_src))
    with tempfile.TemporaryDirectory() as tmp_dir:
        bin_path = Path(tmp_dir) / "prog.bin"
        xml_path = Path(tmp_dir) / "dump.xml"
        bin_path.write_bytes(binary_data)
        code = main(["-i", str(bin_path), "-o", str(xml_path), "-r", mem_range])
        if code != EXIT_SUCCESS:
            raise AssertionError(f"Ожидался код 0, получен {code}")
        root = element_tree.fromstring(xml_path.read_text(encoding="utf-8"))
        return [int(cell.text or "0") for cell in root.findall("cell")]


class TestUvmFull(unittest.TestCase):
    """Проверка всех этапов разработки ассемблера и интерпретатора УВМ."""

    def test_stage1_and_stage2_specification(self) -> None:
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

    def test_stage3_copy_array(self) -> None:
        """Проверка копирования массива из Этапа 3 в объединённой памяти."""
        values = _run_yaml_dump("programs/copy_array.yaml", "40:44")
        self.assertEqual(values, EXPECTED_COPY_ARRAY)

    def test_stage4_single_sgn_operations(self) -> None:
        """Проверка унарной операции АЛУ sgn() из Этапа 4."""
        self.assertEqual(compute_sgn(10), 1)
        self.assertEqual(compute_sgn(0), 0)
        self.assertEqual(compute_sgn(-10), -1)
        values = _run_yaml_dump("programs/sgn_test.yaml", "20:23")
        self.assertEqual(values, [1, 0, -1, -1])

    def test_stage5_vector_sgn_in_place(self) -> None:
        """Проверка тестовой задачи Этапа 5: sgn() над вектором длины 6."""
        values = _run_yaml_dump("programs/vector_sgn.yaml", "40:45")
        self.assertEqual(values, EXPECTED_VECTOR_SGN)

    def test_stage5_three_examples_execution(self) -> None:
        """Проверка трёх примеров программ на различных наборах данных."""
        sensors = _run_yaml_dump("programs/example1_sensors.yaml", "40:43")
        self.assertEqual(sensors, EXPECTED_SENSORS_SGN)

        indirect = _run_yaml_dump("programs/example2_indirect.yaml", "30:31")
        self.assertEqual(indirect, [-99, -1])

        bounds = _run_yaml_dump("programs/example3_boundaries.yaml", "20:22")
        self.assertEqual(bounds, EXPECTED_BOUNDARIES_SGN)

    def test_error_handling_and_xml_structure(self) -> None:
        """Проверка валидации диапазонов, границ операндов и XML-дампа."""
        mem = [0] * 10
        mem[3] = -1
        root = element_tree.fromstring(build_xml_dump(mem, 3, 3))
        self.assertEqual(root.tag, "memory")
        self.assertEqual(root.findall("cell")[0].attrib["address"], "3")
        self.assertEqual(root.findall("cell")[0].text, "-1")

        with self.assertRaises(AssemblyError):
            translate_to_ir("program:\n  - op: load_const\n    B: 2048\n")
        with self.assertRaises(RuntimeUvmError):
            parse_address_range("15:5")
        with self.assertRaises(RuntimeUvmError):
            run_uvm(b"\x01\x02")
        self.assertEqual(
            main(["-i", "no_file.bin", "-o", "out.xml", "-r", "0:1"]),
            EXIT_ERROR,
        )


if __name__ == "__main__":
    unittest.main()
