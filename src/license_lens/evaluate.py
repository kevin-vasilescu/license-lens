"""Expression evaluation against a policy."""

from __future__ import annotations

from license_lens import expr
from license_lens.licenses import DOWNGRADING_EXCEPTIONS, canonical_id, category_of
from license_lens.policy import Policy, Verdict


def leaf_category(leaf: expr.Id) -> str | None:
    """Category of a leaf, applying known exceptions; None when unknown."""
    canon = canonical_id(leaf.name)
    cat = category_of(canon) if canon else None
    if (
        cat == "strong-copyleft"
        and leaf.exception
        and leaf.exception.lower() in DOWNGRADING_EXCEPTIONS
    ):
        return "weak-copyleft"
    return cat


def verdict(node: expr.Node, policy: Policy) -> Verdict:
    """Evaluate a parsed expression: OR takes the best, AND the worst."""
    if isinstance(node, expr.Id):
        cat = leaf_category(node)
        canon = canonical_id(node.name)
        if cat is None or canon is None:
            return Verdict.UNKNOWN
        return policy.id_verdict(canon, cat)
    if isinstance(node, expr.Group):
        return verdict(node.inner, policy)
    left, right = verdict(node.left, policy), verdict(node.right, policy)
    if isinstance(node, expr.Or):
        return min(left, right)
    return max(left, right)
