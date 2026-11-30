# Changelog

## 0.1.0 - 2026-12-01

- Check that each line amount equals quantity times unit price, within `--tolerance` (default 0.01).
- Optional `--total` file: sum line amounts by document key and compare with the stated total. `--format json`.
- Zero runtime dependencies. Tests and example outputs are checked on Python 3.10-3.13.
