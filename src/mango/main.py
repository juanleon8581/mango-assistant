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
        usage="mango [-h] [-l] [-V] [CAT MACRO [PARAMS ...]]",
        description="Run macros from the TUI (no arguments) or inline from the shell.",
        epilog=(
            "examples:\n"
            "  mango                     open the TUI\n"
            "  mango b uu                run macro 'uu' of category 'b'\n"
            "  mango g bc feature/x      params follow the macro, in order\n"
            "  mango g bc                missing params are asked in the terminal\n"
            "  mango --list              list all categories and macros\n"
            "\n"
            "'b>uu' and b:uu (quoted, '>' is a shell redirect) are also accepted."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "target",
        nargs="*",
        metavar="CAT MACRO [PARAMS ...]",
        help="category shortcut, macro shortcut, then the macro's params",
    )
    parser.add_argument("-l", "--list", action="store_true", help="list macros and exit")
    parser.add_argument("-V", "--version", action="version", version=f"mango {version('mango-tui')}")
    return parser


def _print_list(config: Config) -> None:
    for cat in config.categories.values():
        print(f"[{cat.shortcut}] {cat.name}")
        for macro in cat.macros.values():
            hint = "".join(f" <{p.name}>" for p in macro.params)
            print(f"  mango {cat.shortcut} {macro.shortcut}{hint}  —  {macro.description}")


def _split_target(target: list[str]) -> tuple[str, list[str]]:
    """Return (shortcut 'cat>mac', params) from `CAT MACRO ...` or `cat>mac ...`."""
    if ">" in target[0] or ":" in target[0]:
        return target[0], target[1:]
    if len(target) < 2:
        raise ValueError(
            f"Missing macro shortcut after '{target[0]}'. Use: mango {target[0]} <macro> "
            "(see mango --list)"
        )
    return f"{target[0]}>{target[1]}", target[2:]


def _collect_params(macro: Macro, given: list[str]) -> dict[str, str]:
    if len(given) > len(macro.params):
        raise ValueError(
            f"Macro takes {len(macro.params)} param(s) but {len(given)} were given"
        )
    values: dict[str, str] = {}
    for i, param in enumerate(macro.params):
        values[param.name] = given[i] if i < len(given) else input(f"{param.prompt}: ")
    return values


def _run_inline(config: Config, target: list[str]) -> int:
    from .runner import run_macro_direct

    try:
        shortcut, given = _split_target(target)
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

    if not args.target and not args.list:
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
    sys.exit(_run_inline(config, args.target))
