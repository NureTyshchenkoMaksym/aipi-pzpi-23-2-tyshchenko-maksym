from .errors import DecisionError

SCHEMAS = {
    "lookup_http_method": {"name"},
    "check_property": {"name", "property_name"},
    "finish": {"answer"},
}


def validate_decision(data: object) -> dict:
    if not isinstance(data, dict) or set(data) != {"action", "arguments", "decision_summary"}:
        raise DecisionError("expected action, arguments, decision_summary")
    action, args, summary = data["action"], data["arguments"], data["decision_summary"]
    if not isinstance(action, str) or action not in SCHEMAS:
        raise DecisionError("unknown action")
    if not isinstance(args, dict) or set(args) != SCHEMAS[action]:
        raise DecisionError("incorrect argument keys")
    if any(not isinstance(v, str) or not v.strip() or len(v) > 10000 for v in args.values()):
        raise DecisionError("arguments must be nonempty strings")
    if not isinstance(summary, str) or not summary.strip() or len(summary) > 300:
        raise DecisionError("invalid decision_summary")
    if action == "check_property" and args["property_name"].strip().casefold() not in {
        "safe",
        "idempotent",
    }:
        raise DecisionError("unsupported property")
    return data
