# Markdown Alt Text Audit

Find inline and reference-style Markdown images whose alternative text is empty. Reports each issue with its source line number. Images with descriptive alt text are left alone.

## Requirements

- Python 3.11 or later
- No dependencies or network access

## Usage

```powershell
py markdown_alt_text_audit.py README.md
Get-Content README.md | py markdown_alt_text_audit.py -
```

Fenced and indented code blocks, inline code spans, and escaped image markers are ignored. Exit codes are `0` when no empty-alt image is found, `1` when issues are found, and `2` for unreadable input. This lightweight scanner does not replace a full CommonMark parser.

## Tests

```powershell
py -3.12 -m unittest discover -s tests -v
py -3.11 -m unittest discover -s tests -v
```

## License

MIT. See [LICENSE](LICENSE).
