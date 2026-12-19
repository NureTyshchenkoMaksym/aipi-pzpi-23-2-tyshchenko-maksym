"""Deterministic control policy, not an LLM: copy actual observations with citations."""

import html
import re

from eval.citations import SOURCE

from .errors import DecisionError


def decision(name, **arguments):
    return {
        "action": name,
        "arguments": arguments,
        "decision_summary": "Локальний контрольний сценарій",
    }


def extract_answer(observations):
    selected = {}
    for obs in observations:
        for match in re.finditer(
            r'<(fragment|note) source="([^"]+)"[^>]*>\n(.*?)\n</\1>',
            obs.get("result", ""),
            flags=re.DOTALL,
        ):
            kind, src, body = match.groups()
            source = html.unescape(src)
            # Read note provides fuller context but always cites the actual source.
            body = html.unescape(body)
            body = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", r"\1", body)
            if kind == "fragment":
                selected[source] = body
            else:
                selected[source] = body
    if not selected:
        return "У базі знань немає перевіреної відповіді."
    return "\n\n".join(f"{body}\n{src}" for src, body in selected.items())


class ScriptedPolicy:
    def __init__(self, steps):
        self.steps = list(steps)
        self.index = 0

    def __call__(self, state):
        if self.index >= len(self.steps):
            raise DecisionError("script exhausted")
        step = self.steps[self.index]
        self.index += 1
        if step == "answer":
            return decision("finish", answer=extract_answer(state.observations))
        if step == "read_first":
            found = [
                SOURCE.findall(o["result"])
                for o in state.observations
                if "result" in o and SOURCE.search(o["result"])
            ]
            if not found:
                return decision("finish", answer="У базі знань немає перевіреної відповіді.")
            source = html.unescape(found[-1][0])[2:-2].split("#", 1)[0]
            return decision("read_note", path=source)
        return step
