# Contributing to tidy

## Set up and test

Use Python 3.11 or newer. From the repository root, create and activate a
virtual environment:

```sh
python -m venv .venv
# On macOS or Linux:
source .venv/bin/activate
# Or, on Windows PowerShell:
# .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]" ruff
python -m pytest -v
python -m ruff check .
```

Use a disposable folder for CLI experiments. In a fresh checkout,
`python scripts/make_sandbox.py` generates a sample folder. Preview it with
`tidy sandbox --dry-run` before trying any command that moves files.

## Propose a change

1. Check existing [issues](https://github.com/Ysk-777/tidy/issues) and
   [pull requests](https://github.com/Ysk-777/tidy/pulls).
2. Fork the repository and make your change on a separate branch. Keep it focused
   and follow the existing style and Ruff configuration.
3. Add a regression test with temporary files when behavior changes. Update the
   README when an option changes.
4. Run the checks above, then open a pull request against `main`. Explain the
   change, link any related issue, and list the checks you ran.

For a bug report, use fictional filenames and redact personal paths from any
command output.
