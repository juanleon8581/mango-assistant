# Changelog

## [0.3.0] - 2026-11-27

### Added

- Interactive steps: mark a step with `interactive: true` to suspend the TUI and give the command the real terminal, so `sudo` passwords and confirmation prompts work. Steps can now be a string or a `{run, interactive}` mapping.
- Inline mode: run macros without opening the TUI with `mango 'b>uu'` (or `mango b:uu`). Params can be passed as arguments or are asked in the terminal; steps run attached to the terminal and mango exits with the failed step's exit code. Also adds `mango --list` and `mango --version`.

[0.3.0]: https://keepachangelog.com/en/1.1.0/
