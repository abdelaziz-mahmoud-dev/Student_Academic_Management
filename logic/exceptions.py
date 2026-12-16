class ValidationError(Exception):
    """Raised by the logic tier when a business rule or input check fails."""
    def __init__(self, message):
        super().__init__(message)
        self.message = message
