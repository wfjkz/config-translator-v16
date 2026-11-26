"""Узлы синтаксического дерева учебного конфигурационного языка."""

from dataclasses import dataclass


@dataclass
class Number:
    """Число в экспоненциальной записи; text — запись из исходного текста."""

    text: str
    value: float


@dataclass
class Array:
    """Массив list( значение, ... )."""

    items: list
    line: int


@dataclass
class Entry:
    """Элемент словаря: имя := значение;"""

    name: str
    value: object
    line: int


@dataclass
class Dictionary:
    """Словарь begin имя := значение; ... end."""

    entries: list
    line: int


@dataclass
class Definition:
    """Объявление константы: (define имя значение);"""

    name: str
    value: object
    line: int


@dataclass
class Reference:
    """Вычисление константы: #{имя}."""

    name: str
    line: int
