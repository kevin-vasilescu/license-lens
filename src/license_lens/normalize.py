"""Normalization of license text."""

from __future__ import annotations

from license_lens import expr
from license_lens.errors import ExprError
from license_lens.licenses import ALIASES, canonical_id


def collapse(text: str) -> str:
    """Collapse runs of whitespace and trim."""
    return " ".join(text.split())


def _render(node: expr.Node) -> str:
    if isinstance(node, expr.Id):
        name = canonical_id(node.name) or node.name
        return f"{name} WITH {node.exception}" if node.exception else name
    if isinstance(node, expr.Group):
        return f"({_render(node.inner)})"
    op = "AND" if isinstance(node, expr.And) else "OR"
    return f"{_render(node.left)} {op} {_render(node.right)}"


def apply_alias(text: str) -> str:
    """Apply whole-field aliases (case-insensitive, whitespace collapsed)."""
    flat = collapse(text)
    return ALIASES.get(flat.lower(), flat)


def parse_normalized(text: str) -> expr.Node | None:
    """Parse text after aliasing; None when unparseable."""
    try:
        return expr.parse(apply_alias(text))
    except ExprError:
        return None


def normalize(text: str) -> str:
    """Return the normalized license text."""
    flat = apply_alias(text)
    try:
        return _render(expr.parse(flat))
    except ExprError:
        return flat
