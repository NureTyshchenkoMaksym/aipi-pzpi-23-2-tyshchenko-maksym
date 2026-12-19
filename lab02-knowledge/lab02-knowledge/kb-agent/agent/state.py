from dataclasses import dataclass, field


@dataclass
class AgentState:
    goal: str
    observations: list[dict] = field(default_factory=list)
    step: int = 0
    llm_calls: int = 0
    actions: int = 0
    status: str = "RUNNING"
    answer: str = ""
