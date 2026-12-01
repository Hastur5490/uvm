"""Модульные тесты Этапов 1-2 ассемблера УВМ (Вариант №3)."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from src.assembler import (
    EXIT_ERROR,
    EXIT_SUCCESS,
    AssemblyError,
    encode_command,
    format_bytes_output,
    main,
    translate_to_ir,
    translate_to_machine_code,
)

EXPECTED_CMD_COUNT = 4
EXPECTED_BIN_LEN = 16


class TestAssemblerStage2(unittest.TestCase):
    """Проверка трансляции в промежуточное и машинное представление УВМ."""

    def test_specification_ir_and_bytes(self) -> None:
        """Проверка соответствия байтов всем тестам из спецификации УВМ."""
        yaml_src = Path("programs/spec_test.yaml").read_text(encoding="utf-8")
        ir = translate_to_ir(yaml_src)
        binary_data = translate_to_machine_code(ir)
        expected_bytes = bytes(
            [
                0x95, 0xF6, 0x00, 0x00,
                0xA0, 0xC3, 0x00, 0x00,
                0x7A, 0x9C, 0x00, 0x00,
                0xB7, 0x42, 0x00, 0x00,
            ]
        )
        self.assertEqual(binary_data, expected_bytes)

    def test_single_command_encoding(self) -> None:
        """Проверка кодирования отдельных инструкций в 4-байтовый формат."""
        self.assertEqual(
            encode_command({"A": 21, "B": 493}), b"\x95\xf6\x00\x00"
        )
        self.assertEqual(
            encode_command({"A": 32, "B": 391}), b"\xa0\xc3\x00\x00"
        )
        self.assertEqual(
            encode_command({"A": 122, "B": 312}), b"\x7a\x9c\x00\x00"
        )
        self.assertEqual(
            encode_command({"A": 55, "B": 133}), b"\xb7\x42\x00\x00"
        )

    def test_formatted_hex_output(self) -> None:
        """Проверка форматирования машинного кода в байтовый вид."""
        raw = bytes([0x95, 0xF6, 0x00, 0x00, 0xB7, 0x42, 0x00, 0x00])
        text = format_bytes_output(raw)
        self.assertEqual(
            text, "0x95, 0xF6, 0x00, 0x00\n0xB7, 0x42, 0x00, 0x00"
        )

    def test_invalid_opcode_and_bounds(self) -> None:
        """Проверка обработки неизвестных команд и выхода поля B за границы."""
        with self.assertRaises(AssemblyError):
            translate_to_ir("program:\n  - op: unknown_op\n    B: 10\n")
        with self.assertRaises(AssemblyError):
            translate_to_ir("program:\n  - op: load_const\n    B: 5000\n")

    def test_cli_writes_binary_and_prints_count(self) -> None:
        """Проверка записи бинарного файла и вывода числа команд в CLI."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_bin = Path(tmp_dir) / "out.bin"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(
                    ["-i", "programs/spec_test.yaml", "-o", str(out_bin), "-t"]
                )
            self.assertEqual(code, EXIT_SUCCESS)
            self.assertEqual(len(out_bin.read_bytes()), EXPECTED_BIN_LEN)
            stdout_text = buf.getvalue()
            self.assertIn(
                f"Число ассемблированных команд: {EXPECTED_CMD_COUNT}",
                stdout_text,
            )
            self.assertIn("0x95, 0xF6, 0x00, 0x00", stdout_text)
            self.assertIn("0xA0, 0xC3, 0x00, 0x00", stdout_text)
            self.assertIn("0x7A, 0x9C, 0x00, 0x00", stdout_text)
            self.assertIn("0xB7, 0x42, 0x00, 0x00", stdout_text)

    def test_cli_missing_input_file(self) -> None:
        """Проверка возврата кода ошибки при отсутствии входного файла."""
        code = main(["-i", "missing.yaml", "-o", "out.bin"])
        self.assertEqual(code, EXIT_ERROR)


if __name__ == "__main__":
    unittest.main()
