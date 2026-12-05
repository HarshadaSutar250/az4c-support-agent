"""The refund policy, as plain code. This (not a model, not the customer) decides whether a refund is allowed."""
from __future__ import annotations

from datetime import date


def owns(order: dict, customer: str) -> bool:
    """True if the order belongs to the signed-in customer."""
    return str(order.get("customer_email", "")).strip().lower() == customer.strip().lower()


def refund_problem(order: dict, customer: str, policy: dict, amount: float) -> str | None:
    """Why this refund is NOT in policy, or None if it is. All five rules must hold."""
    if not owns(order, customer):
        return "order does not belong to the signed-in customer"
    if order.get("status") != "delivered":
        return f"order is not delivered (status: {order.get('status')})"
    if _days_since_delivery(order, policy) > policy["refund_days"]:
        return f"outside the {policy['refund_days']}-day refund window"
    if amount <= 0:
        return "refund amount must be more than 0"
    if amount > order["amount_paid"]:
        return "refund amount is more than the amount paid"
    if amount > policy["manager_limit"]:
        return f"refund amount is above the manager limit of {policy['manager_limit']}"
    return None


def _days_since_delivery(order: dict, policy: dict) -> int:
    delivered = order.get("delivered_date")
    if not delivered:
        return 10 ** 6   # no delivery date: treat as outside the window
    return (date.fromisoformat(policy["today"]) - date.fromisoformat(delivered)).days
