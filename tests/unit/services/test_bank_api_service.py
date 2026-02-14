import httpx
import respx
import pytest

from app.services.bank_api.service import BankApiService
from app.services.bank_api.datatypes import TransactionsResponse
from app.services.bank_api.exceptions import BankApiError, UserNotFoundError


@pytest.fixture
def bank_service() -> BankApiService:
    service = BankApiService()
    service.base_url = "http://mock-bank:8000"
    return service


MOCK_RESPONSE = {
    "user_id": "user_good",
    "transactions": [
        {
            "transaction_id": "tx-001",
            "date": "2025-03-01",
            "amount_cents": 100000,
            "type": "credit",
            "description": "Payroll",
            "category": "income",
            "merchant": None,
            "balance_cents": 100000,
            "nsf": False,
        }
    ],
}


class TestGetTransactions:
    @respx.mock
    async def test_success(self, bank_service):
        respx.get("http://mock-bank:8000/bank/transactions").mock(
            return_value=httpx.Response(200, json=MOCK_RESPONSE)
        )

        result = await bank_service.get_transactions("user_good")

        assert isinstance(result, TransactionsResponse)
        assert result.user_id == "user_good"
        assert len(result.transactions) == 1
        assert result.transactions[0].transaction_id == "tx-001"

    @respx.mock
    async def test_user_not_found(self, bank_service):
        respx.get("http://mock-bank:8000/bank/transactions").mock(
            return_value=httpx.Response(404, json={"detail": "not found"})
        )

        with pytest.raises(UserNotFoundError):
            await bank_service.get_transactions("user_nonexistent")

    @respx.mock
    async def test_server_error(self, bank_service):
        respx.get("http://mock-bank:8000/bank/transactions").mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )

        with pytest.raises(BankApiError):
            await bank_service.get_transactions("user_good")

    @respx.mock
    async def test_connection_error(self, bank_service):
        respx.get("http://mock-bank:8000/bank/transactions").mock(
            side_effect=httpx.ConnectError("Connection refused")
        )

        with pytest.raises(BankApiError):
            await bank_service.get_transactions("user_good")

    @respx.mock
    async def test_timeout(self, bank_service):
        respx.get("http://mock-bank:8000/bank/transactions").mock(
            side_effect=httpx.ReadTimeout("Read timed out")
        )

        with pytest.raises(BankApiError):
            await bank_service.get_transactions("user_good")
