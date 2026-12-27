# Contributing

1. Create a virtual environment and run `pip install -e .[dev]`.
2. Run `ruff check .` and `pytest`.
3. Test expectations must come from hand calculation, never from the code under test.
4. Keep the package free of runtime dependencies and network access.
