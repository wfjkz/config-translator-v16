"""Преобразование вычисленных значений в XML.

Корневой элемент — <config>. Каждое значение верхнего уровня
записывается элементом <value>, элемент словаря — элементом с именем
ключа, элемент массива — элементом <item>. Тип значения указывается
атрибутом type (number, array, dict), число записывается так, как оно
было записано в исходном тексте:

    <config>
      <value type="dict">
        <mass type="number">2.5e0</mass>
        <axes type="array">
          <item type="number">1e0</item>
        </axes>
      </value>
    </config>
"""

import xml.etree.ElementTree as ET

ROOT_TAG = "config"
VALUE_TAG = "value"
ITEM_TAG = "item"
INDENT = "  "
DECLARATION = '<?xml version="1.0" encoding="UTF-8"?>'


def fill(element, value):
    """Записывает значение в элемент: тип в атрибут, данные внутрь."""
    if isinstance(value, dict):
        element.set("type", "dict")
        for name, item in value.items():
            fill(ET.SubElement(element, name), item)
    elif isinstance(value, list):
        element.set("type", "array")
        for item in value:
            fill(ET.SubElement(element, ITEM_TAG), item)
    else:
        element.set("type", "number")
        element.text = value.text


def to_xml(values):
    """Возвращает XML-документ для списка значений верхнего уровня."""
    root = ET.Element(ROOT_TAG)
    for value in values:
        fill(ET.SubElement(root, VALUE_TAG), value)
    ET.indent(root, space=INDENT)
    return DECLARATION + "\n" + ET.tostring(root, encoding="unicode") + "\n"
