class InputError(ValueError):
    def __init__(self, field: str, message: str, code: str = "invalid_input"):
        self.field = field
        self.code = code
        super().__init__(f"{field}: {message}")

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "field": self.field, "message": str(self)}
