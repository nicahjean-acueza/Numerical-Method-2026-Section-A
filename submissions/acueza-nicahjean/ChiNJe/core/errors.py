"""Fatal analysis failures. A failure must never return fabricated or zero-filled results."""


class AnalysisError(Exception):
    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = list(details or [])

class AnalysisReadinessError(AnalysisError):
    """Analysis was refused because the model is not analysis-ready."""
