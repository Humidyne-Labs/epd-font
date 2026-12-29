# Contributing to `epd-font`

Thank you for contributing to `epd-font`. For system topology and runtime invariants, see [`ARCHITECTURE.md`](ARCHITECTURE.md).

## Toolchain Prerequisites

- **Python:** `>= 3.11, < 3.14` (declared in [`pyproject.toml`](pyproject.toml); local `.venv` targets Python `3.12`)
- **Dev Dependencies:** `pytest`, `ruff`, `mypy`, and `types-PyYAML` (installed via `pip install -e ".[dev]"`)
- **Optional (Iosevka donor builds only):** Node.js + `npm` on `PATH` and a local Iosevka repository checkout

## Required Local Gates

Run all four gates from the repository root before opening or updating a pull request (always run `ruff check --fix` **before** `ruff format` when applying autofixes):

```bash
ruff check epd_v5
ruff format --check epd_v5
mypy epd_v5
pytest -q
```

`pyproject.toml` configures strict Ruff rules (`line-length = 88`, Google docstrings, McCabe complexity `<= 10`, max 5 args / 3 positional args, zero positional booleans) and `mypy` `strict = true` with typed `NDArray[...]` annotations.

## Review Rubric

Use [Conventional Comments](https://conventionalcomments.org/) prefixes (`issue (blocking):`, `suggestion (blocking):`, `suggestion (non-blocking):`, `todo:`, `question:`, `praise:`) with exact `file:line` citations when reviewing changes.
