from .errors import DecisionError

SCHEMAS = {"search_knowledge": {"query"}, "read_note": {"path"}, "finish": {"answer"}}


def validate_decision(data):
    if not isinstance(data, dict) or set(data) != {"action", "arguments", "decision_summary"}:
        raise DecisionError("expected action, arguments, decision_summary")
    action, args, summary = data["action"], data["arguments"], data["decision_summary"]
    if not isinstance(action, str) or action not in SCHEMAS:
        raise DecisionError("unknown action")
    allowed = SCHEMAS[action]
    if not isinstance(args, dict) or (
        set(args) != allowed
        and not (action == "search_knowledge" and set(args) == allowed | {"tag"})
    ):
        raise DecisionError("incorrect arguments")
    if any(
        not isinstance(v, str) or not v.strip() or len(v) > 10000
        for k, v in args.items()
        if k != "tag"
    ):
        raise DecisionError("arguments must be nonempty strings")
    if "tag" in args and (not isinstance(args["tag"], str) or len(args["tag"]) > 120):
        raise DecisionError("invalid tag")
    if not isinstance(summary, str) or not summary.strip() or len(summary) > 300:
        raise DecisionError("invalid decision_summary")
    return data
