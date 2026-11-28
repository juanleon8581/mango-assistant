import re
import subprocess
from typing import Callable

from .config import Macro, interpolate


def _validate_steps(macro: Macro, params: dict[str, str]) -> None:
    param_names = set(params.keys())
    for step in macro.steps:
        for match in re.finditer(r"\{(\w+)\}", step.run):
            name = match.group(1)
            if name not in param_names:
                raise ValueError(
                    f"Step '{step.run}' references undefined param '{name}'"
                )


def run_step(command: str, cwd: str, on_output: Callable[[str], None]) -> int:
    proc = subprocess.Popen(
        command,
        shell=True,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        text=True,
        bufsize=1,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        on_output(line.rstrip())
    proc.wait()
    return proc.returncode


def run_macro(
    macro: Macro,
    params: dict[str, str],
    cwd: str,
    on_output: Callable[[str], None],
    run_interactive: Callable[[str, str], int] | None = None,
) -> tuple[bool, int | None, str | None]:
    """Run steps in order. Steps marked `interactive` are delegated to
    `run_interactive(cmd, cwd)`, which must give the command the real terminal
    (stdin/stdout) and return its exit code. Without it they run captured."""
    _validate_steps(macro, params)
    total = len(macro.steps)
    for i, step in enumerate(macro.steps, 1):
        cmd = interpolate(step.run, params)
        on_output(f"[bold cyan][step {i}/{total}][/] $ {cmd}")
        if step.interactive and run_interactive is not None:
            rc = run_interactive(cmd, cwd)
        else:
            rc = run_step(cmd, cwd, on_output)
        if rc != 0:
            return False, rc, cmd
    return True, None, None


def run_macro_direct(
    macro: Macro,
    params: dict[str, str],
    cwd: str,
) -> tuple[bool, int | None, str | None]:
    """Run a macro attached to the real terminal (no TUI, no output capture).

    Every step inherits stdin/stdout/stderr, so sudo and confirmation prompts
    work and `interactive` is irrelevant. First non-zero exit code aborts.
    """
    _validate_steps(macro, params)
    total = len(macro.steps)
    for i, step in enumerate(macro.steps, 1):
        cmd = interpolate(step.run, params)
        print(f"[step {i}/{total}] $ {cmd}", flush=True)
        rc = subprocess.run(cmd, shell=True, cwd=cwd).returncode
        if rc != 0:
            return False, rc, cmd
    return True, None, None
