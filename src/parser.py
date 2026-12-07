"""Синтаксис языка и трансляция дерева Lark в JSON-совместимые значения."""

from dataclasses import dataclass
import math
from pathlib import Path

from lark import Lark, Transformer


GRAMMAR = Lark.open(
    Path(__file__).with_name("config.lark"), parser="lalr",
    propagate_positions=True,
)


@dataclass(frozen=True)
class Reference:
    """Ссылка на вычисленную константу."""
    name: str
    line: int
    column: int


@dataclass(frozen=True)
class Dictionary:
    """Пары словаря с токенами имён для диагностики дублей."""
    entries: list


class SyntaxTree(Transformer):
    """Преобразовать дерево Lark в числа, ссылки и словари."""

    def number(self, items):
        """Сохранить токен числа для точной диагностики диапазона."""
        return items[0]

    def reference(self, items):
        """Запомнить имя и положение ссылки."""
        token = items[0]
        return Reference(str(token), token.line, token.column)

    def entry(self, items):
        """Собрать пару имени и значения."""
        return tuple(items)

    def dictionary(self, items):
        """Сохранить структуру словаря до подстановки констант."""
        return Dictionary(items)

    def definition(self, items):
        """Собрать имя объявления и его выражение."""
        return tuple(items)

    def start(self, items):
        """Отделить объявления от результирующего выражения."""
        return items[:-1], items[-1]


def resolve(value, constants):
    """Вычислить значение в окружении ранее объявленных констант."""
    if isinstance(value, Reference):
        if value.name not in constants:
            raise ValueError(f"{value.line}:{value.column}: "
                             f"неизвестная константа {value.name}")
        return constants[value.name]
    if isinstance(value, Dictionary):
        result = {}
        for key, item in value.entries:
            add_unique(result, key, resolve(item, constants))
        return result
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{value.line}:{value.column}: число вне диапазона")
    return number


def add_unique(mapping, token, value):
    """Вставить значение с проверкой повторного имени."""
    name = str(token)
    if name in mapping:
        raise ValueError(f"{token.line}:{token.column}: повтор имени {name}")
    mapping[name] = value


def translate(source):
    """Разобрать программу и вернуть значение для записи в JSON."""
    definitions, value = SyntaxTree().transform(GRAMMAR.parse(source))
    constants = {}
    for name, expression in definitions:
        add_unique(constants, name, resolve(expression, constants))
    return resolve(value, constants)
