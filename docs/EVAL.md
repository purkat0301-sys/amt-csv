# How amt-csv was checked

The arithmetic is ordinary multiplication and addition, recomputed with `Decimal`.

- 2 x 12.50 is 25.00, and 4 x 3.00 is 12.00. `examples/lines-clean.csv` plus `examples/invoices-clean.csv` use those figures (invoice INV-100 totals 37.00). CI requires a clean report.
- `examples/lines.csv` writes 24.00 for the 2 x 12.50 line. The unit tests require `amount-mismatch` and that 25.00 appears in the message. The totals file states 37.00 and 10.00 where the line sums are 36.00 and 12.50, includes a total with no lines, and omits a document that has lines. CI diffs the full output.
- `--tolerance 1.00` treats the 24.00 vs 25.00 difference as clean.

This is not a test against a live billing system. Locale-specific decimal commas are not parsed in 0.1.0.
