class DecisionError(ValueError):
    """A recoverable invalid model decision."""


class ModelError(RuntimeError):
    """A critical transport/authentication error; no secrets retained."""
