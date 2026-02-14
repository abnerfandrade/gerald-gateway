import uuid
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.models import BnplDecision
from app.repositories.base import BaseRepository
from .datatypes import BnplDecisionCreate, BnplDecisionUpdate, BnplDecisionFilters
from .exceptions import (
    BnplDecisionNotFoundError,
    BnplDecisionCreateError,
    BnplDecisionDeleteError,
    BnplDecisionUpdateError,
)


class BnplDecisionRepository(
    BaseRepository[BnplDecision, BnplDecisionCreate, BnplDecisionUpdate, BnplDecisionFilters]
):
    model = BnplDecision

    async def create(self, data: BnplDecisionCreate) -> BnplDecision:
        """Create a new BNPL decision record.

        Args:
            data: BnplDecisionCreate schema.

        Returns:
            BnplDecision: The created BnplDecision instance.

        Raises:
            BnplDecisionCreateError: If the database operation fails.
        """
        try:
            instance = BnplDecision(**data.model_dump())

            self.session.add(instance)
            await self.session.flush()
            await self.session.refresh(instance)

            return instance
        except Exception as e:
            raise BnplDecisionCreateError(f"Failed to create BnplDecision: {e}") from e

    async def get_by_id(self, id: uuid.UUID) -> Optional[BnplDecision]:
        """Retrieve a BNPL decision by its primary key.

        Args:
            id: UUID of the decision to retrieve.

        Returns:
            Optional[BnplDecision]: The BnplDecision instance if found, None otherwise.
        """
        query = select(BnplDecision).where(BnplDecision.id == id)
        result = await self.session.execute(query)

        return result.scalar_one_or_none()

    async def get_all(
        self,
        filters: Optional[BnplDecisionFilters] = None,
    ) -> Sequence[BnplDecision]:
        """List BNPL decisions with eager-loaded plans (avoids N+1 queries).

        Args:
            filters: BnplDecisionFilters schema.

        Returns:
            Sequence[BnplDecision]: A sequence of BnplDecision instances with plans eager-loaded.
        """
        query = select(BnplDecision).options(selectinload(BnplDecision.plans))

        filter_map = {
            'user_id': lambda v: query.where(BnplDecision.user_id == v),
            'approved': lambda v: query.where(BnplDecision.approved == v),
            'requested_cents_min': lambda v: query.where(BnplDecision.requested_cents >= v),
            'requested_cents_max': lambda v: query.where(BnplDecision.requested_cents <= v),
            'credit_limit_cents_min': lambda v: query.where(BnplDecision.credit_limit_cents >= v),
            'credit_limit_cents_max': lambda v: query.where(BnplDecision.credit_limit_cents <= v),
            'amount_granted_cents_min': lambda v: query.where(BnplDecision.amount_granted_cents >= v),
            'amount_granted_cents_max': lambda v: query.where(BnplDecision.amount_granted_cents <= v),
            'score_numeric_min': lambda v: query.where(BnplDecision.score_numeric >= v),
            'score_numeric_max': lambda v: query.where(BnplDecision.score_numeric <= v),
            'score_band': lambda v: query.where(BnplDecision.score_band == v),
            'created_after': lambda v: query.where(BnplDecision.created_at >= v),
            'created_before': lambda v: query.where(BnplDecision.created_at <= v),
        }

        if filters is not None:
            for field, value in filters.model_dump(exclude_unset=True).items():
                if value is not None:
                    query = filter_map[field](value)

        result = await self.session.execute(query)

        return result.scalars().all()

    async def update(self, id: uuid.UUID, data: BnplDecisionUpdate) -> Optional[BnplDecision]:
        """Partially update a BNPL decision by its primary key.

        Args:
            id: UUID of the decision to update.
            data: BnplDecisionUpdate schema.

        Returns:
            Optional[BnplDecision]: The updated BnplDecision instance.

        Raises:
            BnplDecisionNotFoundError: If no decision exists with the given id.
            BnplDecisionUpdateError: If the database operation fails.
        """
        try:
            instance = await self.get_by_id(id)
            if instance is None:
                raise BnplDecisionNotFoundError(f"BnplDecision '{id}' not found")

            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(instance, field, value)

            await self.session.flush()
            await self.session.refresh(instance)

            return instance
        except BnplDecisionNotFoundError:
            raise
        except Exception as e:
            raise BnplDecisionUpdateError(f"Failed to update BnplDecision '{id}': {e}") from e

    async def delete(self, id: uuid.UUID) -> bool:
        """Delete a BNPL decision by its primary key.

        Args:
            id: UUID of the decision to delete.

        Returns:
            bool: True if the record was successfully deleted.

        Raises:
            BnplDecisionNotFoundError: If no decision exists with the given id.
            BnplDecisionDeleteError: If the database operation fails.
        """
        try:
            instance = await self.get_by_id(id)
            if instance is None:
                raise BnplDecisionNotFoundError(str(id))

            await self.session.delete(instance)
            await self.session.flush()

            return True
        except BnplDecisionNotFoundError:
            raise
        except Exception as e:
            raise BnplDecisionDeleteError(f"Failed to delete BnplDecision '{id}': {e}") from e
