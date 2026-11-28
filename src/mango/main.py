import argparse
import sys
from importlib.metadata import version
from pathlib import Path

from .config import Config, Macro, ensure_config, find_macro, get_config_path, load_config
from .merger import merge_configs


def _load() -> Config:
    config_path = get_config_path()
    try:
        ensure_config(config_path.parent)
        merge_configs(config_path.parent)
        return load_config(config_path)
    except Exception as exc:
        print(f"mango: config error — {exc}", file=sys.stderr)
        sys.exit(1)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mango",
        description="Run macros from the TUI (no arguments) or inline (mango <cat>><mac>).",
        epilog="In most shells '>' is a redirect: quote it ('b>uu') or use ':' (b:uu).",
    )
    parser.add_argument("shortcut", nargs="?", help="macro shortcut, e.g. 'g>bc' or g:bc")
    parser.add_argument("params", nargs="*", help="values for the macro's params, in order")
    parser.add_argument("-l", "--list", action="store_true", help="list macros and exit")
    parser.add_argument("-V", "--version", action="version", version=f"mango {version('mango-tui')}")
    return parser


def _print_list(config: Config) -> None:
    for cat in config.categories.values():
        print(f"{cat.shortcut}  {cat.name}")
        for macro in cat.macros.values():
            hint = "".join(f" <{p.name}>" for p in macro.params)
            print(f"  {cat.shortcut}>{macro.shortcut}{hint}  {macro.description}")


def _collect_params(macro: Macro, given: list[str]) -> dict[str, str]:
    if len(given) > len(macro.params):
        raise ValueError(
            f"Macro takes {len(macro.params)} param(s) but {len(given)} were given"
        )
    values: dict[str, str] = {}
    for i, param in enumerate(macro.params):
        values[param.name] = given[i] if i < len(given) else input(f"{param.prompt}: ")
    return values


def _run_inline(config: Config, shortcut: str, given: list[str]) -> int:
    from .runner import run_macro_direct

    try:
        macro = find_macro(config, shortcut)
        params = _collect_params(macro, given)
        success, exit_code, failed_step = run_macro_direct(
            macro, params, str(Path.cwd())
        )
    except ValueError as exc:
        print(f"mango: {exc}", file=sys.stderr)
        return 2
    except (KeyboardInterrupt, EOFError):
        print("\nmango: cancelled", file=sys.stderr)
        return 130
    if not success:
        print(f"mango: step failed (exit {exit_code}): {failed_step}", file=sys.stderr)
        return exit_code or 1
    return 0


def main() -> None:
    args = _build_parser().parse_args()

    if args.shortcut is None and not args.list:
        from .tui.app import MangoApp
        from .updater import check_for_update

        update_info = check_for_update()
        config = _load()
        MangoApp(config=config, cwd=str(Path.cwd()), update_info=update_info).run()
        return

    config = _load()
    if args.list:
        _print_list(config)
        return
    sys.exit(_run_inline(config, args.shortcut, args.params))
