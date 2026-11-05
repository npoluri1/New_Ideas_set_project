# AUTO-DOCUMENTATION: logical comments: examples/23-agent-awareness/simple.py
# Purpose: Minimal agent awareness: a scope policy whose assert_scope fails closed
#          on forbidden actions, plus low-confidence escalation, all in pure stdlib.
#          Mirrors src/core/awareness.py::ScopePolicy / assert_scope.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.


# Purpose: Define the class `ScopePolicy` and its public responsibility.
class ScopePolicy:
    """Declarative description of what the agent may and may not do.

    The default is the tightest possible: no write actions (read_only) and an empty
    allowlist means the agent has no powers until the operator grants them.
    """

    def __init__(self, read_only=False, allowed_actions=None, forbidden_actions=None,
                 max_confidence_gap=0.4, escalation_channel="human_supervisor"):
        self.read_only = read_only
        self.allowed_actions = list(allowed_actions or [])
        self.forbidden_actions = list(forbidden_actions or [])
        self.max_confidence_gap = max_confidence_gap
        self.escalation_channel = escalation_channel

    def assert_scope(self, action):
        """Fail-closed check: raise PermissionError when the action is out of scope.

        Decision order mirrors the production engine: forbidden list first, then the
        read-only flag, then the allowlist. An explicit no always beats an implicit yes.
        """
        if action in self.forbidden_actions:
            raise PermissionError(f"action '{action}' is explicitly forbidden")
        if self.read_only and not action.startswith("read_"):
            raise PermissionError("agent is read-only; write actions are denied")
        if self.allowed_actions and action not in self.allowed_actions:
            raise PermissionError(f"action '{action}' is not on the allowlist")
        return True

    def should_escalate(self, confidence):
        """Return True when confidence is too far below 1.0 to act autonomously."""
        return confidence < (1.0 - self.max_confidence_gap)


def main():
    """Show a permitted read, two denied writes, and an escalation threshold."""
    policy = ScopePolicy(read_only=True, allowed_actions=["read_market_data"],
                         forbidden_actions=["delete_account"])
    print("read ok:", policy.assert_scope("read_market_data"))
    for action in ("delete_account", "place_order"):
        try:
            policy.assert_scope(action)
        except PermissionError as exc:
            print("denied:", action, "->", exc)
    print("confidence 0.90 escalate?", policy.should_escalate(0.90))  # gap 0.10 < 0.4
    print("confidence 0.50 escalate?", policy.should_escalate(0.50))  # gap 0.50 >= 0.4


if __name__ == "__main__":
    main()
