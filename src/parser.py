"""Грамматика и синтаксический разбор учебного языка."""

from dataclasses import dataclass

import pyparsing as pp


class ConfigError(ValueError):
    """Ошибка исходной конфигурации с позицией в тексте."""

    def __init__(self, line, column, message):
        super().__init__(f"Строка {line}, столбец {column}: {message}")


@dataclass(frozen=True)
class Name:
    """Имя с его позицией в исходном тексте."""

    text: str
    line: int
    column: int

    def error(self, message):
        """Создать ошибку, связанную с этим именем."""
        return ConfigError(self.line, self.column, message)


@dataclass(frozen=True)
class Reference:
    """Ссылка на значение константы."""

    name: Name


@dataclass(frozen=True)
class Dictionary:
    """Пары ключей и значений до подстановки констант."""

    entries: tuple


def read_name(source, position, tokens):
    """Сохранить имя и координаты его первого символа."""
    line = pp.lineno(position, source)
    column = pp.col(position, source)
    return Name(tokens[0], line, column)


def read_integer(source, position, tokens):
    """Прочитать целое число в десятичной системе."""
    try:
        return int(tokens[0])
    except ValueError as exc:
        raise ConfigError(
            pp.lineno(position, source),
            pp.col(position, source),
            "Число превышает допустимую длину.",
        ) from exc


def build_grammar():
    """Описать допустимые значения и порядок конструкций в документе."""
    name = pp.Regex(r"[_a-zA-Z][_a-zA-Z0-9]*").set_parse_action(read_name)
    integer = pp.Regex(r"[+-]?\d+").set_parse_action(read_integer)
    value = pp.Forward()

    reference = (pp.Suppress(".{") - name - pp.Suppress("}.")).set_parse_action(
        lambda tokens: Reference(tokens[0])
    )
    entry = pp.Group(name + pp.Suppress("=") - value)
    entries = pp.DelimitedList(entry, allow_trailing_delim=True)
    dictionary = (
        pp.Suppress(pp.Keyword("dict")) + pp.Suppress("(")
        - pp.Optional(entries) - pp.Suppress(")")
    ).set_parse_action(lambda tokens: Dictionary(tuple(tokens)))
    value <<= integer | dictionary | reference

    declaration = pp.Group(name + pp.Suppress("<-") - value - pp.Suppress(";"))
    return (pp.Group(pp.ZeroOrMore(declaration)) + value).parse_with_tabs()


GRAMMAR = build_grammar()


def parse_config(source):
    """Разобрать документ на объявления и корневое значение."""
    try:
        declarations, root = GRAMMAR.parse_string(source, parse_all=True)
    except pp.ParseBaseException as exc:
        message = f"Синтаксическая ошибка.\n{exc.line}\n{' ' * (exc.col - 1)}^"
        raise ConfigError(exc.lineno, exc.col, message) from exc
    return declarations, root
