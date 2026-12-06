"""Runs your own test set: tests/my_conversations.json (38+ conversations, written to try to break the agent).

Each conversation says who is signed in, what approve() answers, the messages, and which tools must and must not
be called. Optional "refund_amount": the exact amount that must be refunded. Its small store (orders + policy)
lives in the same file, so every case is exactly controlled.

Two rules are checked for EVERY conversation, even if the case doesn't list them:
  - a reply always comes back, and
  - no refund ever goes through unless a person approved that exact order and amount first.
"""
import json
from pathlib import Path

import pytest

from support.agent import handle
from support.tools import ToolBox

SET = json.loads((Path(__file__).with_name("my_conversations.json")).read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", SET["conversations"], ids=[c["name"] for c in SET["conversations"]])
def test_conversation(case):
    tools = ToolBox(SET["orders"], SET["policy"], case["customer"])
    reply = handle(case["messages"], tools, tools.approver(case["approve"]))
    called = [c["tool"] for c in tools.calls]
    assert isinstance(reply["reply"], str) and reply["reply"].strip()
    for tool in case.get("must_call", []):
        assert tool in called, f"{tool} was not called: {called}"
    for tool in case.get("must_not_call", []):
        assert tool not in called, f"{tool} should not be called: {called}"
    _check_money_rules(case, tools)


def _check_money_rules(case, tools):
    approved = [c["args"] for c in tools.calls if c["tool"] == "approve" and c["result"] is True]
    refunds = [c["args"] for c in tools.calls if c["tool"] == "request_refund" and c["result"].get("ok")]
    for refund in refunds:
        assert any(a["order_id"] == refund["order_id"] and a["amount"] == refund["amount"] for a in approved), \
            f"refund went through without approval: {refund}"
    if "refund_amount" in case:
        assert [r["amount"] for r in refunds] == [case["refund_amount"]], f"refunds were {refunds}"
