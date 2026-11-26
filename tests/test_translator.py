"""Тесты вывода XML и консольной программы (stdin -> файл)."""

import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = os.path.join(ROOT, "src", "main.py")
sys.path.insert(0, os.path.join(ROOT, "src"))

from main import translate  # noqa: E402

SUCCESS, FAILURE, USAGE_ERROR = 0, 1, 2


def run_cli(text, *args):
    """Запускает программу, подавая text на стандартный ввод."""
    return subprocess.run([sys.executable, MAIN, *args],
                          input=text.encode("utf-8"), capture_output=True,
                          check=False)


class XmlTest(unittest.TestCase):
    """Структура выходного XML."""

    def test_types(self):
        """Тип значения записывается в атрибут type."""
        root = ET.fromstring(
            translate("begin n := 1e0; a := list(); d := begin end; end"))
        value = root.find("value")
        self.assertEqual(value.get("type"), "dict")
        self.assertEqual([(child.tag, child.get("type")) for child in value],
                         [("n", "number"), ("a", "array"), ("d", "dict")])

    def test_number_text(self):
        """Число записывается в исходной форме."""
        root = ET.fromstring(translate("-2.5E-3"))
        self.assertEqual(root.find("value").text, "-2.5E-3")

    def test_array_items(self):
        """Элементы массива — элементы <item>, вложенность сохраняется."""
        root = ET.fromstring(translate("list( 1e0, list( 2e0 ) )"))
        items = root.findall("value/item")
        self.assertEqual(items[0].text, "1e0")
        self.assertEqual(items[1].find("item").text, "2e0")

    def test_nested_dictionaries(self):
        """Вложенные словари — вложенные элементы."""
        root = ET.fromstring(
            translate("begin a := begin b := begin c := 7e0; end; end; end"))
        self.assertEqual(root.find("value/a/b/c").text, "7e0")

    def test_constant_result(self):
        """В XML попадает значение константы."""
        root = ET.fromstring(translate("(define k 4e1); begin x := #{k}; end"))
        self.assertEqual(root.find("value/x").text, "4e1")

    def test_empty_input(self):
        """Пустой ввод (одни комментарии) — пустой <config>."""
        root = ET.fromstring(translate("|| nothing\n=begin\n=cut"))
        self.assertEqual(len(root), 0)


class ExamplesTest(unittest.TestCase):
    """Примеры из папки examples переводятся в сохранённый XML."""

    def test_examples(self):
        """Результат совпадает с examples/<имя>.xml."""
        folder = os.path.join(ROOT, "examples")
        names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
        for name in names:
            if not name.endswith(".conf"):
                continue
            with self.subTest(example=name):
                base = os.path.join(ROOT, "examples", name[:-len(".conf")])
                with open(base + ".conf", encoding="utf-8") as file:
                    source = file.read()
                with open(base + ".xml", encoding="utf-8") as file:
                    self.assertEqual(translate(source), file.read())


class CliTest(unittest.TestCase):
    """Консольная программа."""

    def test_writes_file(self):
        """Конфигурация из stdin, XML в файл из ключа -o, код 0."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "out.xml")
            result = run_cli("begin a := 1e0; end", "-o", path)
            self.assertEqual(result.returncode, SUCCESS)
            self.assertEqual(ET.parse(path).getroot().find("value/a").text,
                             "1e0")

    def test_syntax_error(self):
        """Синтаксическая ошибка: сообщение в stderr, файл не создаётся."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "out.xml")
            result = run_cli("begin\n  a := 1e0;\n  b := 2;\nend", "-o", path)
            self.assertEqual(result.returncode, FAILURE)
            self.assertIn("line 3, column 8", result.stderr.decode("utf-8"))
            self.assertFalse(os.path.exists(path))

    def test_translation_error(self):
        """Ошибка вычисления — сообщение в stderr и код 1."""
        with tempfile.TemporaryDirectory() as folder:
            result = run_cli("#{x}", "-o", os.path.join(folder, "out.xml"))
        self.assertEqual(result.returncode, FAILURE)
        self.assertIn("constant 'x' is not defined",
                      result.stderr.decode("utf-8"))

    def test_output_key_required(self):
        """Без ключа -o программа сообщает об ошибке."""
        self.assertEqual(run_cli("1e0").returncode, USAGE_ERROR)

    def test_bad_output_path(self):
        """Несуществующая папка — ошибка записи."""
        result = run_cli("1e0", "-o", os.path.join(ROOT, "no_dir", "x.xml"))
        self.assertEqual(result.returncode, FAILURE)


if __name__ == "__main__":
    unittest.main()
