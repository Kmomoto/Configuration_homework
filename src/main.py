"""Транслятор учебного конфигурационного языка в JSON."""

import argparse
import json
from pathlib import Path
import sys

from lark.exceptions import UnexpectedInput

from parser import translate


def main(argv=None):
    """Прочитать stdin, разобрать конфигурацию и сохранить результат."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("-o", "--output", required=True, type=Path)
    args = cli.parse_args(argv)
    source = sys.stdin.read()
    try:
        value = translate(source)
        data = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)
        args.output.write_text(data + "\n", encoding="utf-8")
    except UnexpectedInput as error:
        cli.exit(1, f"Ошибка синтаксиса {error.line}:{error.column}:\n"
                 f"{error.get_context(source)}")
    except (ValueError, OSError) as error:
        cli.exit(1, f"Ошибка: {error}\n")


if __name__ == "__main__":
    main()
