"""Тесты синтаксического разбора: числа, массивы, словари, комментарии."""

import os
import sys
import unittest

import pyparsing as pp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from grammar import parse  # noqa: E402
from nodes import Array, Dictionary, Number  # noqa: E402


def entries(node):
    """Возвращает элементы словаря в виде {имя: значение}."""
    return {entry.name: entry.value for entry in node.entries}


class NumberTest(unittest.TestCase):
    """Числа: [+-]?\\d+\\.?\\d*[eE][+-]?\\d+."""

    def test_numbers(self):
        """Знак, дробная часть, точка без дробной части, регистр e/E."""
        cases = {"1e3": 1000.0, "-2.5E-3": -0.0025, "+1E+2": 100.0,
                 "3.e2": 300.0, "0e0": 0.0, "12.75e1": 127.5}
        for text, value in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse(text), [Number(text, value)])

    def test_exponent_required(self):
        """Без экспоненты число не распознаётся."""
        for text in ("42", "1.5", "e5", "1e", "1e5x"):
            with self.subTest(text=text):
                with self.assertRaises(pp.ParseBaseException):
                    parse(text)


class ArrayTest(unittest.TestCase):
    """Массивы: list( значение, ... )."""

    def test_array(self):
        """Массив чисел."""
        node = parse("list( 1e0, 2e0, 3e0 )")[0]
        self.assertIsInstance(node, Array)
        self.assertEqual([item.value for item in node.items],
                         [1.0, 2.0, 3.0])

    def test_empty_and_nested(self):
        """Пустой массив и массивы внутри массивов."""
        node = parse("list( list(), list( 1e0, list( 2e0 ) ) )")[0]
        self.assertEqual(node.items[0].items, [])
        self.assertEqual(node.items[1].items[1].items[0].value, 2.0)

    def test_errors(self):
        """Лишняя запятая, нет запятой, нет скобки."""
        cases = {"list(1e0,)": (1, 9), "list(1e0 2e0)": (1, 10),
                 "list(1e0": (1, 9), "list 1e0": (1, 6)}
        for text, position in cases.items():
            with self.subTest(text=text):
                with self.assertRaises(pp.ParseBaseException) as error:
                    parse(text)
                self.assertEqual((error.exception.lineno,
                                  error.exception.col), position)


class DictionaryTest(unittest.TestCase):
    """Словари: begin имя := значение; ... end."""

    def test_flat(self):
        """Словарь с числами и массивом."""
        node = parse("begin a := 1e0; b := list( 2e0 ); end")[0]
        self.assertIsInstance(node, Dictionary)
        self.assertEqual(list(entries(node)), ["a", "b"])

    def test_empty_and_nested(self):
        """Пустой словарь и словари внутри словарей и массивов."""
        node = parse("begin a := begin b := begin end; end; "
                     "c := list( begin d := 1e0; end ); end")[0]
        self.assertEqual(entries(entries(entries(node)["a"])["b"]), {})
        inner = entries(node)["c"].items[0]
        self.assertEqual(entries(inner)["d"].value, 1.0)

    def test_keyword_like_names(self):
        """list, begin и define могут быть именами, end — нет."""
        node = parse("begin list := 1e0; begin := 2e0; define := 3e0; end")
        self.assertEqual(list(entries(node[0])), ["list", "begin", "define"])
        with self.assertRaises(pp.ParseBaseException):
            parse("begin end := 1e0; end")

    def test_line_numbers(self):
        """Для элементов запоминается номер строки."""
        node = parse("begin\n  a := 1e0;\n  b := 2e0;\nend")[0]
        self.assertEqual([entry.line for entry in node.entries], [2, 3])

    def test_errors(self):
        """Ошибки указывают на место внутри словаря."""
        cases = {"begin a := 1e0 end": (1, 16),
                 "begin a = 1e0; end": (1, 9),
                 "begin a := 1e0;": (1, 16),
                 "begin\n  a := ;\nend": (2, 8),
                 "begin 1a := 1e0; end": (1, 7)}
        for text, position in cases.items():
            with self.subTest(text=text):
                with self.assertRaises(pp.ParseBaseException) as error:
                    parse(text)
                self.assertEqual((error.exception.lineno,
                                  error.exception.col), position)


class CommentTest(unittest.TestCase):
    """Комментарии: || ... и =begin ... =cut."""

    def test_line_comments(self):
        """|| в начале строки и после значения."""
        text = "|| header\nbegin a := 1e0; || first\n b := 2e0; end || tail"
        self.assertEqual(list(entries(parse(text)[0])), ["a", "b"])

    def test_block_comment(self):
        """Многострочный комментарий, в том числе внутри словаря."""
        text = ("=begin\nописание\nконфигурации\n=cut\n"
                "begin\n=begin\nскрыто\n=cut\n a := 1e0;\nend")
        self.assertEqual(list(entries(parse(text)[0])), ["a"])

    def test_comment_hides_code(self):
        """Код внутри комментария не разбирается."""
        self.assertEqual(parse("=begin\nbegin broken\n=cut\n|| 42"), [])

    def test_unclosed_block(self):
        """Незакрытый =begin — синтаксическая ошибка."""
        with self.assertRaises(pp.ParseBaseException):
            parse("=begin\nне закрыт\n1e0")


if __name__ == "__main__":
    unittest.main()
