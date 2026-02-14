import httpx

from app.config import settings
from app.services.bank_api.exceptions import BankApiError, UserNotFoundError
from app.services.bank_api.datatypes import TransactionsResponse


class BankApiService:
    """HTTP client for the Bank API."""

    def __init__(self) -> None:
        self.base_url = settings.BANK_API_BASE.rstrip("/")

    async def get_transactions(self, user_id: str) -> TransactionsResponse:
        """Fetch the transaction history for a user.

        Args:
            user_id: The user identifier (e.g. "user_good").

        Returns:
            TransactionsResponse with the user's transactions.

        Raises:
            UserNotFoundError: If the user does not exist in the Bank API.
            BankApiError: If the Bank API returns an unexpected error.
        """
        try:
            url = f"{self.base_url}/bank/transactions"

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, params={"user_id": user_id})

            response.raise_for_status()

            return TransactionsResponse.model_validate(response.json())

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise UserNotFoundError(f"User '{user_id}' not found in Bank API") from e
            raise BankApiError(f"Bank API returned error: {e.response.status_code} {e.response.text}") from e
        except Exception as e:
            raise BankApiError(f"Unexpected error: {str(e)}") from e
