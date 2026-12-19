"""Offline deterministic test double, not a language model. Explicitly scripted."""

from .errors import DecisionError


def action(action_name, **args):
    return {"action": action_name, "arguments": args, "decision_summary": "Контрольний сценарій"}


class ScriptedPolicy:
    def __init__(self, steps):
        self.steps = list(steps)
        self.index = 0

    def __call__(self, state):
        if self.index >= len(self.steps):
            raise DecisionError("script exhausted")
        item = self.steps[self.index]
        self.index += 1
        if item == "answer_from_observations":
            facts = [x["result"] for x in state.observations if not x["result"].startswith("ERROR")]
            text = "\n".join(
                "У базі немає перевірених відомостей: " + r if r.startswith("NOT_FOUND") else r
                for r in facts
            )
            return action(
                "finish", answer=text or "HTTP задає семантику запитів клієнта до сервера."
            )
        return item
