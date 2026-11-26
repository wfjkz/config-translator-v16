"""Вычисления на этапе трансляции: объявление и подстановка констант."""

from nodes import Array, Definition, Dictionary, Reference


class TranslationError(Exception):
    """Ошибка трансляции с номером строки исходного текста."""

    def __init__(self, message, line):
        """Сохраняет сообщение и номер строки."""
        super().__init__(f"line {line}: {message}")
        self.line = line


class Evaluator:
    """Вычисляет значения, запоминая объявленные константы.

    Результат вычисления: Number для числа, list для массива,
    dict для словаря.
    """

    def __init__(self):
        """Создаёт пустую таблицу констант."""
        self.constants = {}

    def run(self, statements):
        """Выполняет объявления и возвращает вычисленные значения."""
        values = []
        for statement in statements:
            if isinstance(statement, Definition):
                self.define(statement)
            else:
                values.append(self.evaluate(statement))
        return values

    def define(self, definition):
        """Объявляет константу; повторное объявление — ошибка."""
        if definition.name in self.constants:
            raise TranslationError(
                f"constant '{definition.name}' is already defined",
                definition.line)
        self.constants[definition.name] = self.evaluate(definition.value)

    def evaluate(self, node):
        """Вычисляет значение: число, массив, словарь или #{имя}."""
        if isinstance(node, Dictionary):
            return self.evaluate_dictionary(node)
        if isinstance(node, Array):
            return [self.evaluate(item) for item in node.items]
        if isinstance(node, Reference):
            return self.lookup(node)
        return node

    def evaluate_dictionary(self, node):
        """Вычисляет словарь; повторяющиеся имена — ошибка."""
        result = {}
        for entry in node.entries:
            if entry.name in result:
                raise TranslationError(
                    f"duplicate key '{entry.name}' in dictionary", entry.line)
            result[entry.name] = self.evaluate(entry.value)
        return result

    def lookup(self, reference):
        """Возвращает значение константы, объявленной ранее."""
        if reference.name not in self.constants:
            raise TranslationError(
                f"constant '{reference.name}' is not defined", reference.line)
        return self.constants[reference.name]
