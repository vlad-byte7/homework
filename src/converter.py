"""Подстановка констант и сериализация результата в YAML."""

from .parser import Dictionary, Reference, parse_config


def resolve_value(value, constants):
    """Вычислить значение, подставляя ранее объявленные константы."""
    if isinstance(value, Reference):
        name = value.name
        if name.text not in constants:
            raise name.error(f"Константа «{name.text}» не объявлена.")
        return constants[name.text]

    if isinstance(value, Dictionary):
        return resolve_dictionary(value.entries, constants)

    return value


def resolve_dictionary(entries, constants):
    """Собрать словарь, проверяя уникальность его ключей."""
    result = {}
    for name, value in entries:
        if name.text in result:
            raise name.error(f"Ключ «{name.text}» повторяется в словаре.")
        result[name.text] = resolve_value(value, constants)
    return result


def evaluate(declarations, root):
    """Вычислить объявления по порядку, затем корневое значение."""
    constants = {}
    for name, value in declarations:
        if name.text in constants:
            raise name.error(f"Константа «{name.text}» уже объявлена.")
        constants[name.text] = resolve_value(value, constants)
    return resolve_value(root, constants)


def yaml_lines(value, indent=""):
    """Сформировать строки YAML для целых чисел и словарей."""
    if isinstance(value, int):
        yield f"{indent}{value}"
        return

    if not value:
        yield f"{indent}{{}}"
        return

    for key, child in value.items():
        prefix = f'{indent}"{key}":'
        if isinstance(child, int):
            yield f"{prefix} {child}"
        elif child:
            yield prefix
            yield from yaml_lines(child, indent + "  ")
        else:
            yield f"{prefix} {{}}"


def convert_to_yaml(source):
    """Преобразовать исходный текст в один YAML-документ."""
    declarations, root = parse_config(source)
    result = evaluate(declarations, root)
    return "\n".join(yaml_lines(result)) + "\n"
