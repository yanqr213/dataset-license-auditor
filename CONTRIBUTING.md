# Contributing

Thanks for improving Dataset License Auditor.

## Local Setup

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

## Guidelines

- Keep the tool offline and deterministic.
- Do not add network calls, provider APIs, or token requirements.
- Keep rule changes explicit and documented in the README.
- Add tests for parser, rule, scoring, reporting, and CLI behavior.
- Do not commit generated reports, caches, virtual environments, or local files.

## Pull Requests

Please include the reason for the change, examples when behavior changes, and the output of the unittest command.
