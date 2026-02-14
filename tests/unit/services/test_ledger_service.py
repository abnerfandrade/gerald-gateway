import uuid
import httpx
import pytest
import respx
from unittest.mock import MagicMock

from app.services.ledger.exceptions import LedgerError


def _make_webhook_model(
    webhook_id: uuid.UUID | None = None,
    target_url: str = "http://mock-ledger:8000/webhook",
    payload: dict | None = None,
    status: str = "pending",
    attempts: int = 0,
):
    mock = MagicMock()
    mock.id = webhook_id or uuid.uuid4()
    mock.target_url = target_url
    mock.payload = payload or {"event_type": "loan_created", "user_id": "user_good"}
    mock.status = status
    mock.attempts = attempts
    mock.last_attempt_at = None
    return mock


class TestSendDecisionWebhook:
    @respx.mock
    async def test_success(self, ledger_service, mock_webhook_repository):
        webhook = _make_webhook_model()
        mock_webhook_repository.get_by_id.return_value = webhook
        mock_webhook_repository.update.return_value = webhook

        respx.post(webhook.target_url).mock(
            return_value=httpx.Response(200, json={"status": "ok"})
        )

        await ledger_service.send_decision_webhook(str(webhook.id))

        mock_webhook_repository.get_by_id.assert_awaited_once()
        mock_webhook_repository.update.assert_awaited_once()
        update_call = mock_webhook_repository.update.call_args
        update_data = update_call[0][1]
        assert update_data.status == "sent"
        assert update_data.attempts == 1

    async def test_webhook_not_found(self, ledger_service, mock_webhook_repository):
        mock_webhook_repository.get_by_id.return_value = None

        with pytest.raises(LedgerError, match="not found"):
            await ledger_service.send_decision_webhook(str(uuid.uuid4()))

    @respx.mock
    async def test_http_error_marks_failed(self, ledger_service, mock_webhook_repository):
        webhook = _make_webhook_model()
        mock_webhook_repository.get_by_id.return_value = webhook
        mock_webhook_repository.update.return_value = webhook

        respx.post(webhook.target_url).mock(
            return_value=httpx.Response(500, text="Server Error")
        )

        with pytest.raises(LedgerError):
            await ledger_service.send_decision_webhook(str(webhook.id))

        update_call = mock_webhook_repository.update.call_args
        update_data = update_call[0][1]
        assert update_data.status == "failed"

    @respx.mock
    async def test_connection_error_marks_failed(self, ledger_service, mock_webhook_repository):
        webhook = _make_webhook_model()
        mock_webhook_repository.get_by_id.return_value = webhook
        mock_webhook_repository.update.return_value = webhook

        respx.post(webhook.target_url).mock(
            side_effect=httpx.ConnectError("Connection refused")
        )

        with pytest.raises(LedgerError):
            await ledger_service.send_decision_webhook(str(webhook.id))

    @respx.mock
    async def test_increments_attempt_count(self, ledger_service, mock_webhook_repository):
        webhook = _make_webhook_model(attempts=2)
        mock_webhook_repository.get_by_id.return_value = webhook
        mock_webhook_repository.update.return_value = webhook

        respx.post(webhook.target_url).mock(
            return_value=httpx.Response(200, json={"ok": True})
        )

        await ledger_service.send_decision_webhook(str(webhook.id))

        update_data = mock_webhook_repository.update.call_args[0][1]
        assert update_data.attempts == 3
