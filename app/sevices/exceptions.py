class PasswordManagerError(Exception):
    def __init__(self, message: str = "") -> None:
        self.message = message

    def __str__(self) -> str:
        message = self.message
        return message

    def __repr__(self) -> str:
        return f"{type(self).__name__}('{self}')"


class InvalidMasterPassword(PasswordManagerError):
    pass


class MasterPasswordExpired(PasswordManagerError):
    pass


class UserNotFound(PasswordManagerError):
    pass
