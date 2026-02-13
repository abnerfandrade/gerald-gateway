import uuid
from typing import Optional, Sequence

from sqlalchemy import select

from app.db.models import BnplPlan
from app.repositories.base import BaseRepository
from .datatypes import BnplPlanCreate, BnplPlanUpdate, BnplPlanFilters
from .exceptions import (
    BnplPlanNotFoundError,
    BnplPlanCreateError,
    BnplPlanDeleteError,
    BnplPlanUpdateError,
)


class BnplPlanRepository(
    BaseRepository[BnplPlan, BnplPlanCreate, BnplPlanUpdate, BnplPlanFilters]
):
    model = BnplPlan

    async def create(self, data: BnplPlanCreate) -> BnplPlan:
        """Create a new BNPL plan record.

        Args:
            data: BnplPlanCreate schema.

        Returns:
            BnplPlan: The created BnplPlan instance.

        Raises:
            BnplPlanCreateError: If the database operation fails.
        """
        try:
            instance = BnplPlan(**data.model_dump())

            self.session.add(instance)
            await self.session.flush()
            await self.session.refresh(instance)

            return instance
        except Exception as e:
            raise BnplPlanCreateError(f"Failed to create BnplPlan: {e}") from e

    async def get_by_id(self, id: uuid.UUID) -> Optional[BnplPlan]:
        """Retrieve a BNPL plan by its primary key.

        Args:
            id: UUID of the plan to retrieve.

        Returns:
            Optional[BnplPlan]: The BnplPlan instance if found, None otherwise.
        """
        query = select(BnplPlan).where(BnplPlan.id == id)
        result = await self.session.execute(query)

        return result.scalar_one_or_none()

    async def get_all(
        self,
        filters: Optional[BnplPlanFilters] = None,
    ) -> Sequence[BnplPlan]:
        """List BNPL plans with optional filters.

        Args:
            filters: BnplPlanFilters schema.

        Returns:
            Sequence[BnplPlan]: A sequence of BnplPlan instances matching the given filters.
        """
        query = select(BnplPlan)

        filter_map = {
            'user_id': lambda v: query.where(BnplPlan.user_id == v),
            'decision_id': lambda v: query.where(BnplPlan.decision_id == v),
            'total_cents_min': lambda v: query.where(BnplPlan.total_cents >= v),
            'total_cents_max': lambda v: query.where(BnplPlan.total_cents <= v),
            'created_after': lambda v: query.where(BnplPlan.created_at >= v),
            'created_before': lambda v: query.where(BnplPlan.created_at <= v),
        }

        if filters is not None:
            for field, value in filters.model_dump(exclude_unset=True).items():
                if value is not None:
                    query = filter_map[field](value)

        result = await self.session.execute(query)

        return result.scalars().all()

    async def update(self, id: uuid.UUID, data: BnplPlanUpdate) -> Optional[BnplPlan]:
        """Partially update a BNPL plan by its primary key.

        Args:
            id: UUID of the plan to update.
            data: BnplPlanUpdate schema.

        Returns:
            Optional[BnplPlan]: The updated BnplPlan instance.

        Raises:
            BnplPlanNotFoundError: If no plan exists with the given id.
            BnplPlanUpdateError: If the database operation fails.
        """
        try:
            instance = await self.get_by_id(id)
            if instance is None:
                raise BnplPlanNotFoundError(f"BnplPlan '{id}' not found")

            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(instance, field, value)

            await self.session.flush()
            await self.session.refresh(instance)

            return instance
        except BnplPlanNotFoundError:
            raise
        except Exception as e:
            raise BnplPlanUpdateError(f"Failed to update BnplPlan '{id}': {e}") from e

    async def delete(self, id: uuid.UUID) -> bool:
        """Delete a BNPL plan by its primary key.

        Args:
            id: UUID of the plan to delete.

        Returns:
            bool: True if the record was successfully deleted.

        Raises:
            BnplPlanNotFoundError: If no plan exists with the given id.
            BnplPlanDeleteError: If the database operation fails.
        """
        try:
            instance = await self.get_by_id(id)
            if instance is None:
                raise BnplPlanNotFoundError(str(id))

            await self.session.delete(instance)
            await self.session.flush()

            return True
        except BnplPlanNotFoundError:
            raise
        except Exception as e:
            raise BnplPlanDeleteError(f"Failed to delete BnplPlan '{id}': {e}") from e
