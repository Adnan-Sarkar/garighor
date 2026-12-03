class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


class UpstreamError(Exception):
    def __init__(self, service: str):
        super().__init__(f"{service} is not responding")
        self.service = service
