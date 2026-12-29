# Contributing to Open Embroidery Reader

Contributions are welcome! Please follow these guidelines before opening a pull request.

## Scope & Legal Policy

- **Open formats only:** This project relies on `pyembroidery` and standard machine stitch formats (`.dst`, `.pes`, `.jef`, `.vp3`, `.vip`, `.exp`, `.xxx`, `.u01`, etc.).
- **No proprietary CAD reverse engineering:** Pull requests adding parsers, writers, or binary templates for proprietary CAD formats (such as `.emb`, `.esa`, `.dsg`, or undocumented OLE2/CFB containers) will not be accepted.
- **No copyrighted designs:** Do not commit real client logos, commercial embroidery designs, or proprietary font files in `tests/` or sample folders. Use synthetic stitch patterns generated in code.

## Development Setup

```bash
pip install -r requirements.txt
pip install pytest
pytest tests/ -v
```

## Pull Request Checklist

1. Add or update unit tests in `tests/` using synthetic stitch data.
2. Ensure `pytest tests/ -v` passes with zero failures.
3. Keep functions small, documented, and free of local/hardcoded file paths.
