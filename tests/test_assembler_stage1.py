"""Модульные тесты Этапа 1 ассемблера УВМ (Вариант №3)."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from src.assembler import (
    EXIT_ERROR,
    EXIT_SUCCESS,
    AssemblyError,
    format_ir_output,
    main,
    translate_to_ir,
)


class TestAssemblerStage1(unittest.TestCase):
    """Проверка трансляции YAML во внутреннее представление УВМ."""

    def test_specification_all_four_commands(self) -> None:
        """Проверка всех тестовых команд из спецификации УВМ."""
        yaml_src = Path("programs/spec_test.yaml").read_text(encoding="utf-8")
        ir = translate_to_ir(yaml_src)
        expected = [
            {"A": 21, "B": 493},
            {"A": 32, "B": 391},
            {"A": 122, "B": 312},
            {"A": 55, "B": 133},
        ]
        self.assertEqual(ir, expected)

    def test_formatted_test_output(self) -> None:
        """Проверка текстового вывода полей A и B по формату спецификации."""
        ir = [{"A": 21, "B": 493}, {"A": 55, "B": 133}]
        output = format_ir_output(ir)
        self.assertEqual(output, "(A=21, B=493)\n(A=55, B=133)")

    def test_invalid_opcode_and_bounds(self) -> None:
        """Проверка обработки неизвестных команд и выхода поля B за границы."""
        with self.assertRaises(AssemblyError):
            translate_to_ir("program:\n  - op: unknown_op\n    B: 10\n")
        with self.assertRaises(AssemblyError):
            translate_to_ir("program:\n  - op: load_const\n    B: 5000\n")

    def test_cli_test_mode_execution(self) -> None:
        """Проверка запуска CLI ассемблера в режиме тестирования."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_bin = Path(tmp_dir) / "out.bin"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(
                    ["-i", "programs/spec_test.yaml", "-o", str(out_bin), "-t"]
                )
            self.assertEqual(code, EXIT_SUCCESS)
            self.assertIn("(A=21, B=493)", buf.getvalue())
            self.assertIn("(A=55, B=133)", buf.getvalue())

    def test_cli_missing_input_file(self) -> None:
        """Проверка возврата кода ошибки при отсутствии входного файла."""
        code = main(["-i", "missing.yaml", "-o", "out.bin"])
        self.assertEqual(code, EXIT_ERROR)


if __name__ == "__main__":
    unittest.main()
