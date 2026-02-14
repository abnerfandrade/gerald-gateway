import httpx
from uuid import UUID
from datetime import datetime
from loguru import logger

from app.services.ledger.exceptions import LedgerError
from app.repositories.outbound_webhook import OutboundWebhookRepository, OutboundWebhookUpdate


class LedgerService:
    """HTTP client for the Ledger webhook with persistence."""

    def __init__(self, webhook_repository: OutboundWebhookRepository) -> None:
        self.webhook_repository = webhook_repository

    async def send_decision_webhook(self, webhook_id: str) -> None:
        """Send a decision event to the Ledger service and update webhook status.

        Args:
            webhook_id: The UUID of the webhook to send.

        Raises:
            LedgerError: If the HTTP request fails or returns a non-2xx status.
        """
        try:
            webhook = await self.webhook_repository.get_by_id(UUID(webhook_id))
            if webhook is None:
                raise LedgerError(f"Webhook '{webhook_id}' not found in database")

            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    webhook.target_url,
                    json=webhook.payload,
                )

            response.raise_for_status()

            update_data = OutboundWebhookUpdate(
                status="sent",
                attempts=webhook.attempts + 1,
                last_attempt_at=datetime.now(),
            )
            await self.webhook_repository.update(webhook.id, update_data)

            logger.info(f"Webhook '{webhook_id}' sent successfully")

        except httpx.HTTPError as exc:
            update_data = OutboundWebhookUpdate(
                status="failed",
                attempts=webhook.attempts + 1,
                last_attempt_at=datetime.now(),
            )
            await self.webhook_repository.update(UUID(webhook_id), update_data)

            logger.error(f"Failed to send webhook '{webhook_id}': {exc}")
            raise LedgerError(f"Failed to send webhook: {exc}") from exc
        except Exception as exc:
            try:
                update_data = OutboundWebhookUpdate(
                    status="failed",
                    attempts=webhook.attempts + 1,
                    last_attempt_at=datetime.now(),
                )
                await self.webhook_repository.update(UUID(webhook_id), update_data)
            except Exception as update_exc:
                logger.error(f"Failed to update webhook status: {update_exc}")

            logger.error(f"Unexpected error sending webhook '{webhook_id}': {exc}")
            raise LedgerError(f"Unexpected error: {exc}") from exc
