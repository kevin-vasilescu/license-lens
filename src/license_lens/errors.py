"""Exception types."""


class DataError(Exception):
    """Invalid input data (inventory or policy file)."""


class ExprError(ValueError):
    """An SPDX expression could not be parsed."""
