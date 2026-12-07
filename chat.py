"""Interactive CLI demo for the Basket Lane Safe AI Support Agent.

Run from the repository root:
    python chat.py
    python chat.py --data --customer <email_from_data_orders>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from support.agent import handle
from support.tools import ToolBox

ROOT = Path(__file__).resolve().parent


def _load_store(use_generated_data: bool, customer: str | None) -> tuple[list[dict], dict, str]:
    if use_generated_data:
        orders_path = ROOT / "data" / "orders.json"
        policy_path = ROOT / "data" / "policy.json"
        if not orders_path.exists() or not policy_path.exists():
            raise SystemExit("Generated data not found. Run: python data/generate.py --me <your_email>")
        orders = json.loads(orders_path.read_text(encoding="utf-8"))
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
        selected_customer = customer or orders[0]["customer_email"]
        return orders, policy, selected_customer

    sample = json.loads((ROOT / "tests" / "my_conversations.json").read_text(encoding="utf-8"))
    return sample["orders"], sample["policy"], customer or "test.one@example.com"


def main() -> None:
    parser = argparse.ArgumentParser(description="Interactive User + Admin demo for Basket Lane support agent.")
    parser.add_argument("--data", action="store_true", help="Use generated data/orders.json instead of tests/my_conversations.json.")
    parser.add_argument("--customer", default=None, help="Signed-in customer email (defaults to test.one@example.com).")
    args = parser.parse_args()

    orders, policy, customer = _load_store(args.data, args.customer)
    print(f"Basket Lane Support CLI | Signed-in customer: {customer}")
    print("Commands: type your message, 'reset' to clear chat history, or 'quit' to exit.")

    history: list[dict] = []
    while True:
        try:
            msg = input("\n[USER] > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not msg:
            continue
        if msg.lower() in ("quit", "exit"):
            break
        if msg.lower() == "reset":
            history.clear()
            print("[CHAT RESET]")
            continue

        history.append({"role": "user", "content": msg})
        tools = ToolBox(orders, policy, customer)

        def admin_approve(req: dict) -> bool:
            print(f"[ADMIN APPROVAL REQUEST] {req}")
            ans = input("[ADMIN] Approve refund? (y/n): ").strip().lower() == "y"
            return tools.approver(ans)(req)

        res = handle(history, tools, admin_approve)
        history.append({"role": "assistant", "content": res["reply"]})
        print(f"[AGENT] > {res['reply']}")
        print(f"[TOOLS] > {[(c['tool'], c['args']) for c in tools.calls]}")


if __name__ == "__main__":
    main()
