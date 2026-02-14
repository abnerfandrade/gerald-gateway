class BankApiError(Exception):
    pass


class UserNotFoundError(BankApiError):
    pass
