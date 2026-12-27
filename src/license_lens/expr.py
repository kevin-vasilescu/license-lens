"""SPDX expression tokenizer and recursive-descent parser (pure)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from license_lens.errors import ExprError

_TOKEN = re.compile(r"\s*(\(|\)|[A-Za-z0-9.+-]+)")
_OPS = {"AND", "OR", "WITH"}


@dataclass(frozen=True)
class Id:
    """A license id, optionally with an exception."""

    name: str
    exception: str | None = None


@dataclass(frozen=True)
class Group:
    """A parenthesized sub-expression."""

    inner: Node


@dataclass(frozen=True)
class And:
    """Conjunction."""

    left: Node
    right: Node


@dataclass(frozen=True)
class Or:
    """Disjunction."""

    left: Node
    right: Node


Node = Id | Group | And | Or


def tokenize(text: str) -> list[str]:
    """Split text into tokens.

    Raises:
        ExprError: on an unexpected character.
    """
    tokens: list[str] = []
    pos = 0
    text = text.rstrip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            raise ExprError(f"unexpected character at {pos}")
        tokens.append(m.group(1))
        pos = m.end()
    return tokens


def _is_op(token: str) -> bool:
    return token.upper() in _OPS


class _Parser:
    def __init__(self, tokens: list[str]) -> None:
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> str | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def peek_op(self, op: str) -> bool:
        tok = self.peek()
        return tok is not None and tok.upper() == op

    def take(self) -> str:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def parse_or(self) -> Node:
        node = self.parse_and()
        while self.peek_op("OR"):
            self.take()
            node = Or(node, self.parse_and())
        return node

    def parse_and(self) -> Node:
        node = self.parse_with()
        while self.peek_op("AND"):
            self.take()
            node = And(node, self.parse_with())
        return node

    def parse_with(self) -> Node:
        node = self.parse_primary()
        if self.peek_op("WITH"):
            if not isinstance(node, Id) or node.exception is not None:
                raise ExprError("WITH must follow a license id")
            self.take()
            tok = self.peek()
            if tok is None or tok in "()" or _is_op(tok):
                raise ExprError("WITH needs an exception name")
            node = Id(node.name, self.take())
        return node

    def parse_primary(self) -> Node:
        tok = self.peek()
        if tok is None:
            raise ExprError("unexpected end of expression")
        if tok == "(":
            self.take()
            inner = self.parse_or()
            if self.peek() != ")":
                raise ExprError("unbalanced parentheses")
            self.take()
            return Group(inner)
        if tok == ")" or _is_op(tok):
            raise ExprError(f"unexpected {tok!r}")
        return Id(self.take())


def parse(text: str) -> Node:
    """Parse an SPDX expression.

    Args:
        text: The expression.

    Returns:
        The syntax tree.

    Raises:
        ExprError: if the expression is empty or malformed.
    """
    tokens = tokenize(text)
    if not tokens:
        raise ExprError("empty expression")
    parser = _Parser(tokens)
    node = parser.parse_or()
    if parser.peek() is not None:
        raise ExprError(f"unexpected {parser.peek()!r}")
    return node


def leaves(node: Node) -> list[Id]:
    """Return all id leaves in left-to-right order."""
    if isinstance(node, Id):
        return [node]
    if isinstance(node, Group):
        return leaves(node.inner)
    return leaves(node.left) + leaves(node.right)
