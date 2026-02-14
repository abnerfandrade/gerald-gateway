import uuid
import pytest
from datetime import datetime

from app.repositories.outbound_webhook import (
    OutboundWebhookCreate,
    OutboundWebhookUpdate,
    OutboundWebhookFilters,
)
from app.repositories.outbound_webhook.exceptions import OutboundWebhookNotFoundError


class TestCreate:
    async def test_creates_webhook(self, webhook_repository):
        data = OutboundWebhookCreate(
            event_type="loan_created",
            payload={"user_id": "user_good", "amount": 40000},
            target_url="http://mock-ledger:8000/webhook",
        )

        result = await webhook_repository.create(data)

        assert result.id is not None
        assert result.event_type == "loan_created"
        assert result.status == "pending"
        assert result.attempts == 0

    async def test_creates_with_custom_status(self, webhook_repository):
        data = OutboundWebhookCreate(
            event_type="loan_created",
            payload={"test": True},
            target_url="http://example.com",
            status="sent",
        )

        result = await webhook_repository.create(data)
        assert result.status == "sent"


class TestGetById:
    async def test_returns_existing(self, webhook_repository):
        data = OutboundWebhookCreate(
            event_type="loan_created",
            payload={"test": True},
            target_url="http://example.com",
        )
        created = await webhook_repository.create(data)

        found = await webhook_repository.get_by_id(created.id)
        assert found is not None
        assert found.id == created.id

    async def test_returns_none_for_missing(self, webhook_repository):
        result = await webhook_repository.get_by_id(uuid.uuid4())
        assert result is None


class TestUpdate:
    async def test_updates_status_and_attempts(self, webhook_repository):
        data = OutboundWebhookCreate(
            event_type="loan_created",
            payload={"test": True},
            target_url="http://example.com",
        )
        created = await webhook_repository.create(data)

        now = datetime.now()
        update = OutboundWebhookUpdate(
            status="sent",
            attempts=1,
            last_attempt_at=now,
        )
        updated = await webhook_repository.update(created.id, update)

        assert updated.status == "sent"
        assert updated.attempts == 1
        assert updated.last_attempt_at is not None

    async def test_not_found_raises(self, webhook_repository):
        with pytest.raises(OutboundWebhookNotFoundError):
            await webhook_repository.update(
                uuid.uuid4(),
                OutboundWebhookUpdate(status="failed"),
            )


class TestGetAll:
    async def test_filter_by_status(self, webhook_repository):
        for status in ["pending", "sent", "failed"]:
            data = OutboundWebhookCreate(
                event_type="loan_created",
                payload={"test": True},
                target_url="http://example.com",
                status=status,
            )
            await webhook_repository.create(data)

        filters = OutboundWebhookFilters(status="pending")
        result = await webhook_repository.get_all(filters=filters)
        assert len(result) == 1
        assert result[0].status == "pending"

    async def test_filter_by_event_type(self, webhook_repository):
        data = OutboundWebhookCreate(
            event_type="loan_created",
            payload={"test": True},
            target_url="http://example.com",
        )
        await webhook_repository.create(data)

        filters = OutboundWebhookFilters(event_type="payment_success")
        result = await webhook_repository.get_all(filters=filters)
        assert len(result) == 0


class TestDelete:
    async def test_deletes_existing(self, webhook_repository):
        data = OutboundWebhookCreate(
            event_type="loan_created",
            payload={"test": True},
            target_url="http://example.com",
        )
        created = await webhook_repository.create(data)

        assert await webhook_repository.delete(created.id) is True
        assert await webhook_repository.get_by_id(created.id) is None

    async def test_not_found_raises(self, webhook_repository):
        with pytest.raises(OutboundWebhookNotFoundError):
            await webhook_repository.delete(uuid.uuid4())
