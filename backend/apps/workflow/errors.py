"""Ошибки механизма переходов."""


class WorkflowError(Exception):
    """Нарушение правил перехода между состояниями."""

    def __init__(self, message: str, code: str = "invalid_transition"):
        super().__init__(message)
        self.message = message
        self.code = code
