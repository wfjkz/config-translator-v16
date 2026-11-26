"""Транслятор учебного конфигурационного языка в XML (вариант 16).

Текст конфигурации читается из стандартного ввода, результат на языке
XML записывается в файл, путь к которому задан ключом -o (--output).
Ошибки выводятся в стандартный поток ошибок, файл при этом не создаётся.
"""

import argparse
import sys

import pyparsing as pp

from evaluator import Evaluator, TranslationError
from grammar import parse
from xml_writer import to_xml

UTF8 = "utf-8"


def translate(text):
    """Переводит текст конфигурации в XML."""
    return to_xml(Evaluator().run(parse(text)))


def parse_args(argv):
    """Разбирает ключи командной строки."""
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Транслятор учебного конфигурационного языка в XML. "
                    "Читает stdin, пишет XML в файл.")
    parser.add_argument("-o", "--output", required=True,
                        help="путь к выходному XML-файлу")
    return parser.parse_args(argv)


def format_syntax_error(error):
    """Формирует сообщение о синтаксической ошибке с указателем места."""
    pointer = " " * (error.col - 1) + "^"
    return (f"syntax error: line {error.lineno}, column {error.col}: "
            f"{error.msg}\n  {error.line}\n  {pointer}")


def use_utf8():
    """Включает UTF-8 для ввода и вывода (комментарии на кириллице)."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding=UTF8)


def main(argv=None):
    """Точка входа: stdin -> XML -> файл. Возвращает код завершения."""
    options = parse_args(argv)
    use_utf8()
    try:
        xml = translate(sys.stdin.read())
        with open(options.output, "w", encoding=UTF8) as file:
            file.write(xml)
    except pp.ParseBaseException as error:
        print(format_syntax_error(error), file=sys.stderr)
        return 1
    except TranslationError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"error: cannot write {options.output}: {error.strerror}",
              file=sys.stderr)
        return 1
    print(f"XML written to {options.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
