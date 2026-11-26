"""Грамматика учебного конфигурационного языка (вариант 16).

Синтаксический разбор выполняется библиотекой pyparsing: каждое правило
языка описано отдельным элементом грамматики, а действия разбора
(parse actions) превращают найденный текст в узлы дерева из nodes.py.
Оператор '-' между элементами запрещает откат после ключевого слова
или разделителя, поэтому ошибка указывает точное место в тексте.
"""

import pyparsing as pp

from nodes import (Array, Definition, Dictionary, Entry, Number,
                   Reference)

NUMBER_PATTERN = r"[+-]?\d+\.?\d*[eE][+-]?\d+(?![\w.])"
NAME_PATTERN = r"[a-zA-Z]+"
LINE_COMMENT = r"\|\|[^\n]*"
BLOCK_COMMENT = r"=begin\b[\s\S]*?=cut\b"
END = "end"


def make_number():
    """Число: [+-]?\\d+\\.?\\d*[eE][+-]?\\d+ (экспонента обязательна)."""
    number = pp.Regex(NUMBER_PATTERN).set_name("number")
    number.set_parse_action(
        lambda tokens: Number(tokens[0], float(tokens[0])))
    return number


def make_name():
    """Имя: [a-zA-Z]+.

    Слово end закрывает словарь, поэтому именем быть не может.
    """
    name = pp.Regex(NAME_PATTERN).set_name("name")
    name.add_condition(lambda tokens: tokens[0] != END)
    return name


def make_array(value):
    """Массив: list( значение, значение, ... ); пустой — list()."""
    items = pp.Opt(pp.DelimitedList(value))
    array = (pp.Keyword("list").suppress() - pp.Suppress("(")
             - pp.Group(items) - pp.Suppress(")")).set_name("list(...)")
    array.set_parse_action(
        lambda text, loc, tokens: Array(list(tokens[0]),
                                        pp.lineno(loc, text)))
    return array


def make_dictionary(value, name):
    """Словарь: begin имя := значение; ... end; пустой — begin end."""
    entry = name - pp.Suppress(":=") - value - pp.Suppress(";")
    entry.set_parse_action(
        lambda text, loc, tokens: Entry(tokens[0], tokens[1],
                                        pp.lineno(loc, text)))
    dictionary = (pp.Keyword("begin").suppress()
                  - pp.Group(pp.ZeroOrMore(entry))
                  - pp.Keyword(END).suppress()).set_name("begin ... end")
    dictionary.set_parse_action(
        lambda text, loc, tokens: Dictionary(list(tokens[0]),
                                             pp.lineno(loc, text)))
    return dictionary


def make_reference(name):
    """Вычисление константы на этапе трансляции: #{имя}."""
    reference = (pp.Suppress("#{") - name - pp.Suppress("}")).set_name(
        "#{name}")
    reference.set_parse_action(
        lambda text, loc, tokens: Reference(tokens[0], pp.lineno(loc, text)))
    return reference


def make_definition(value, name):
    """Объявление константы: (define имя значение);"""
    definition = (pp.Suppress("(") + pp.Keyword("define").suppress() - name
                  - value - pp.Suppress(")") - pp.Suppress(";")).set_name(
        "(define name value);")
    definition.set_parse_action(
        lambda text, loc, tokens: Definition(tokens[0], tokens[1],
                                             pp.lineno(loc, text)))
    return definition


def build_grammar():
    """Строит грамматику всего файла конфигурации.

    Файл — последовательность объявлений констант и значений.
    Значение — число, массив, словарь или #{имя} константы.
    Комментарии || ... и =begin ... =cut пропускаются в любом месте.
    """
    name = make_name()
    value = pp.Forward().set_name("value")
    value <<= (make_number() | make_array(value)
               | make_dictionary(value, name)
               | make_reference(name)).set_name("value")
    statement = (make_definition(value, name) | value).set_name(
        "value or (define name value);")
    program = pp.ZeroOrMore(~pp.StringEnd() - statement) + pp.StringEnd()
    program.ignore(pp.Regex(LINE_COMMENT))
    program.ignore(pp.Regex(BLOCK_COMMENT))
    return program


GRAMMAR = build_grammar()


def parse(text):
    """Разбирает текст и возвращает список узлов верхнего уровня.

    При синтаксической ошибке выбрасывает pyparsing.ParseBaseException.
    """
    return list(GRAMMAR.parse_string(text, parse_all=True))
