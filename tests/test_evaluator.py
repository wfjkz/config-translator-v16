"""Тесты констант: (define имя значение); и #{имя}."""

import os
import sys
import unittest

import pyparsing as pp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from evaluator import Evaluator, TranslationError  # noqa: E402
from grammar import parse  # noqa: E402


def run(text):
    """Разбирает и вычисляет конфигурацию, возвращает список значений."""
    return Evaluator().run(parse(text))


def plain(value):
    """Заменяет числа на float, чтобы сравнивать результат проще."""
    if isinstance(value, dict):
        return {name: plain(item) for name, item in value.items()}
    if isinstance(value, list):
        return [plain(item) for item in value]
    return value.value


class DefinitionTest(unittest.TestCase):
    """Объявление констант."""

    def test_definition_is_not_output(self):
        """Объявление само по себе значений не даёт."""
        self.assertEqual(run("(define a 1e0);"), [])

    def test_all_value_types(self):
        """Константой может быть число, массив и словарь."""
        text = ("(define n 5e0); (define a list( 1e0, 2e0 )); "
                "(define d begin x := 3e0; end); "
                "begin n := #{n}; a := #{a}; d := #{d}; end")
        self.assertEqual(plain(run(text)[0]),
                         {"n": 5.0, "a": [1.0, 2.0], "d": {"x": 3.0}})

    def test_constant_from_constant(self):
        """Константу можно объявить через другую константу."""
        self.assertEqual(plain(run("(define a 1e1); (define b #{a}); #{b}")),
                         [10.0])

    def test_redefinition(self):
        """Повторное объявление — ошибка с номером строки."""
        with self.assertRaises(TranslationError) as error:
            run("(define a 1e0);\n(define a 2e0);")
        self.assertEqual(error.exception.line, 2)

    def test_definition_syntax(self):
        """Нет ';', нет имени, нет значения, нет скобки."""
        for text in ("(define a 1e0)", "(define 1e0 2e0);", "(define a);",
                     "(define a 1e0;"):
            with self.subTest(text=text):
                with self.assertRaises(pp.ParseBaseException):
                    parse(text)


class ReferenceTest(unittest.TestCase):
    """Вычисление констант: #{имя}."""

    def test_in_array_and_dictionary(self):
        """#{имя} внутри вложенных массивов и словарей."""
        text = ("(define g 9.81e0); begin a := list( #{g}, list( #{g} ) ); "
                "b := begin c := #{g}; end; end")
        self.assertEqual(plain(run(text)[0]),
                         {"a": [9.81, [9.81]], "b": {"c": 9.81}})

    def test_keeps_number_text(self):
        """Подставляется число в исходной записи."""
        self.assertEqual(run("(define e 1.0E-3); #{e}")[0].text, "1.0E-3")

    def test_undefined(self):
        """Неизвестная константа — ошибка с номером строки."""
        with self.assertRaises(TranslationError) as error:
            run("begin\n  a := #{missing};\nend")
        self.assertEqual(error.exception.line, 2)

    def test_defined_later(self):
        """Константу нельзя использовать до объявления."""
        with self.assertRaises(TranslationError):
            run("#{a} (define a 1e0);")

    def test_self_reference(self):
        """Константа не может ссылаться на себя."""
        with self.assertRaises(TranslationError):
            run("(define a #{a});")

    def test_syntax(self):
        """Пустое имя и незакрытая скобка — синтаксические ошибки."""
        for text in ("#{}", "#{a", "#{1e0}"):
            with self.subTest(text=text):
                with self.assertRaises(pp.ParseBaseException):
                    parse(text)


class DictionaryValuesTest(unittest.TestCase):
    """Вычисление словарей."""

    def test_duplicate_key(self):
        """Повторяющееся имя в словаре — ошибка."""
        with self.assertRaises(TranslationError):
            run("begin a := 1e0; a := 2e0; end")

    def test_same_key_in_different_dictionaries(self):
        """Одинаковые имена в разных словарях допустимы."""
        self.assertEqual(plain(run("begin a := begin a := 1e0; end; end")),
                         [{"a": {"a": 1.0}}])


if __name__ == "__main__":
    unittest.main()
