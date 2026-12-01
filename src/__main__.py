"""Точка входа консольного преобразователя."""

import sys

from .converter import convert_to_yaml
from .parser import ConfigError


def main():
    """Прочитать stdin, вывести YAML или сообщить об ошибке через stderr."""
    try:
        result = convert_to_yaml(sys.stdin.read())
    except ConfigError as exc:
        print(exc, file=sys.stderr)
        return 1

    sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
