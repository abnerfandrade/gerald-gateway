import uuid
from typing import Optional, Sequence

from sqlalchemy import select

from app.db.models import OutboundWebhook
from app.repositories.base import BaseRepository
from .datatypes import OutboundWebhookCreate, OutboundWebhookUpdate, OutboundWebhookFilters
from .exceptions import (
    OutboundWebhookNotFoundError,
    OutboundWebhookCreateError,
    OutboundWebhookDeleteError,
    OutboundWebhookUpdateError,
)


class OutboundWebhookRepository(
    BaseRepository[OutboundWebhook, OutboundWebhookCreate, OutboundWebhookUpdate, OutboundWebhookFilters]
):
    model = OutboundWebhook

    async def create(self, data: OutboundWebhookCreate) -> OutboundWebhook:
        """Create a new outbound webhook record.

        Args:
            data: OutboundWebhookCreate schema.

        Returns:
            OutboundWebhook: The created OutboundWebhook instance.

        Raises:
            OutboundWebhookCreateError: If the database operation fails.
        """
        try:
            instance = OutboundWebhook(**data.model_dump())

            self.session.add(instance)
            await self.session.flush()
            await self.session.refresh(instance)

            return instance
        except Exception as e:
            raise OutboundWebhookCreateError(f"Failed to create OutboundWebhook: {e}") from e

    async def get_by_id(self, id: uuid.UUID) -> Optional[OutboundWebhook]:
        """Retrieve an outbound webhook by its primary key.

        Args:
            id: UUID of the webhook to retrieve.

        Returns:
            Optional[OutboundWebhook]: The OutboundWebhook instance if found, None otherwise.
        """
        query = select(OutboundWebhook).where(OutboundWebhook.id == id)
        result = await self.session.execute(query)

        return result.scalar_one_or_none()

    async def get_all(
        self,
        filters: Optional[OutboundWebhookFilters] = None,
    ) -> Sequence[OutboundWebhook]:
        """List outbound webhooks with optional filters.

        Args:
            filters: OutboundWebhookFilters schema.

        Returns:
            Sequence[OutboundWebhook]: A sequence of OutboundWebhook instances matching the given filters.
        """
        query = select(OutboundWebhook)

        filter_map = {
            'event_type': lambda v: query.where(OutboundWebhook.event_type == v),
            'status': lambda v: query.where(OutboundWebhook.status == v),
            'target_url': lambda v: query.where(OutboundWebhook.target_url == v),
            'attempts_min': lambda v: query.where(OutboundWebhook.attempts >= v),
            'attempts_max': lambda v: query.where(OutboundWebhook.attempts <= v),
            'last_attempt_after': lambda v: query.where(OutboundWebhook.last_attempt_at >= v),
            'last_attempt_before': lambda v: query.where(OutboundWebhook.last_attempt_at <= v),
            'created_after': lambda v: query.where(OutboundWebhook.created_at >= v),
            'created_before': lambda v: query.where(OutboundWebhook.created_at <= v),
        }

        if filters is not None:
            for field, value in filters.model_dump(exclude_unset=True).items():
                if value is not None:
                    query = filter_map[field](value)

        result = await self.session.execute(query)

        return result.scalars().all()

    async def update(self, id: uuid.UUID, data: OutboundWebhookUpdate) -> Optional[OutboundWebhook]:
        """Partially update an outbound webhook by its primary key.

        Args:
            id: UUID of the webhook to update.
            data: OutboundWebhookUpdate schema.

        Returns:
            Optional[OutboundWebhook]: The updated OutboundWebhook instance.

        Raises:
            OutboundWebhookNotFoundError: If no webhook exists with the given id.
            OutboundWebhookUpdateError: If the database operation fails.
        """
        try:
            instance = await self.get_by_id(id)
            if instance is None:
                raise OutboundWebhookNotFoundError(f"OutboundWebhook '{id}' not found")

            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(instance, field, value)

            await self.session.flush()
            await self.session.refresh(instance)

            return instance
        except OutboundWebhookNotFoundError:
            raise
        except Exception as e:
            raise OutboundWebhookUpdateError(f"Failed to update OutboundWebhook '{id}': {e}") from e

    async def delete(self, id: uuid.UUID) -> bool:
        """Delete an outbound webhook by its primary key.

        Args:
            id: UUID of the webhook to delete.

        Returns:
            bool: True if the record was successfully deleted.

        Raises:
            OutboundWebhookNotFoundError: If no webhook exists with the given id.
            OutboundWebhookDeleteError: If the database operation fails.
        """
        try:
            instance = await self.get_by_id(id)
            if instance is None:
                raise OutboundWebhookNotFoundError(str(id))

            await self.session.delete(instance)
            await self.session.flush()

            return True
        except OutboundWebhookNotFoundError:
            raise
        except Exception as e:
            raise OutboundWebhookDeleteError(f"Failed to delete OutboundWebhook '{id}': {e}") from e
