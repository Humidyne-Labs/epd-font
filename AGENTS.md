# `epd-font` Agent Rules & Guardrails

Standing instructions for coding agents operating in `epd-font`. For system architecture, module responsibilities, and hardware/LVGL invariants, read [`ARCHITECTURE.md`](ARCHITECTURE.md). For toolchain prerequisites and local verification commands, read [`CONTRIBUTING.md#required-local-gates`](CONTRIBUTING.md#required-local-gates).

## Hard Constraints

1. **Preserve Formal Specs:** Treat `docs/specs/SPEC-EPD-FONT-001.md` and `docs/specs/HYBRID_SDF_CHECKPOINT.md` as authoritative specifications; do not overwrite or summarize away normative requirements during routine code or doc syncs.
2. **Fail Fast at Boundaries:** Never silently fall back on missing JSON keys, missing license files, unknown semantic roles, missing BDF codepoints, or exceeded flash `.rodata` budgets. Raise the typed domain `*Error` classes in `epd_v5`.
3. **Strict Typing & Lint Hygiene:** Keep `epd_v5/` at zero `ruff check`, zero `ruff format --check`, and zero `mypy` (`strict = true`) errors. Never add blanket `# noqa` or `# type: ignore` suppressions, never use bare `np.ndarray` without `NDArray[...]` dtype arguments, and never use runtime `assert` in production modules.
4. **Autofix Order:** When formatting or autofixing Python code, always run `ruff check --fix epd_v5` **before** `ruff format epd_v5`.
5. **Single Source of Truth in Docs:** Do not copy local gate command blocks, module lists, or directory trees into `README.md` or this file; link to `ARCHITECTURE.md` or `CONTRIBUTING.md#required-local-gates` instead.
6. **Honest Verification:** Run the full gate suite in [`CONTRIBUTING.md#required-local-gates`](CONTRIBUTING.md#required-local-gates) after code edits and report actual pass/fail counts verbatim.
