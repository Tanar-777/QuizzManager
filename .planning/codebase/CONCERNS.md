# Codebase Concerns

## Tech Debt

- **Broad exception handling** — `except Exception` used widely, masking specific error types and making debugging harder
- **Debug print statements** — scattered `print()` calls left in production code paths
- **Unsafe JSON access** — dictionary keys accessed without `.get()` guards, risking `KeyError` crashes on unexpected API responses

## Known Issues

- **Off-by-one in progress tracking** — progress percentage can report incorrectly at phase boundaries
- **Canvas rendering timing** — race conditions between scroll position and widget render; timing-sensitive layout updates
- **Dangling thread references** — background threads not always cancelled on widget destruction, potential use-after-free

## Security

- **API key exposure risk** — API keys read from config/env but no validation that they aren't logged or surfaced in error messages
- **PDF timeout vulnerability** — no hard timeout on PDF extraction; a malformed PDF can hang indefinitely
- **Path traversal concerns** — file paths from user input not sanitized before file operations

## Performance

- **Conservative rendering scheduler** — scroll virtualization uses a fixed refresh interval rather than dirty-flagging, causing unnecessary redraws
- **Full widget rebuilds** — quiz view rebuilds entire widget tree on state changes instead of patching affected nodes
- **Unbounded memory for large files** — PDF extraction loads entire file into memory; no streaming or chunking for large PDFs

## Fragile Areas

- **Exception suppression in card rendering** — errors during card paint are silently swallowed, showing blank cards with no indication of failure
- **Inconsistent answer tracking** — answer state stored in multiple places (widget state + data model) that can diverge
- **Layout fragility** — UI layout relies on fixed pixel offsets that break at non-standard DPI or font sizes

## Scaling Limits

- **UI degrades at 120+ questions** — scrollable frame performance drops noticeably with large question sets
- **Unbounded memory for large notes** — note/explanation fields have no size cap; very long text slows rendering
- **PDF extraction generates temp files** — temp files not always cleaned up after extraction, accumulating over time

## Dependencies at Risk

- **PyMuPDF licensing** — AGPL license has implications if app is ever distributed; needs review for deployment context
- **Hardcoded timeouts** — network timeouts hardcoded as magic numbers scattered across files rather than centralised config

## Missing Features (noted as gaps)

- No analytics or study session history
- No markdown preview for notes/explanations
- No undo/redo for quiz editing

## Test Coverage Gaps

- Exception handling paths untested
- Async race conditions (thread + UI) have no tests
- PDF corruption / malformed input not covered
- API response parsing edge cases not validated
