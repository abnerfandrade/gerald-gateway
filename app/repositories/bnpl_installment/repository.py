import uuid
from typing import Optional, Sequence

from sqlalchemy import select

from app.db.models import BnplInstallment
from app.repositories.base import BaseRepository
from .datatypes import BnplInstallmentCreate, BnplInstallmentUpdate, BnplInstallmentFilters
from .exceptions import (
    BnplInstallmentNotFoundError,
    BnplInstallmentCreateError,
    BnplInstallmentDeleteError,
    BnplInstallmentUpdateError,
)


class BnplInstallmentRepository(
    BaseRepository[BnplInstallment, BnplInstallmentCreate, BnplInstallmentUpdate, BnplInstallmentFilters]
):
    model = BnplInstallment

    async def create(self, data: BnplInstallmentCreate) -> BnplInstallment:
        """Create a new BNPL installment record.

        Args:
            data: BnplInstallmentCreate schema.

        Returns:
            BnplInstallment: The created BnplInstallment instance.

        Raises:
            BnplInstallmentCreateError: If the database operation fails.
        """
        try:
            instance = BnplInstallment(**data.model_dump())

            self.session.add(instance)
            await self.session.flush()
            await self.session.refresh(instance)

            return instance
        except Exception as e:
            raise BnplInstallmentCreateError(f"Failed to create BnplInstallment: {e}") from e

    async def get_by_id(self, id: uuid.UUID) -> Optional[BnplInstallment]:
        """Retrieve a BNPL installment by its primary key.

        Args:
            id: UUID of the installment to retrieve.

        Returns:
            Optional[BnplInstallment]: The BnplInstallment instance if found, None otherwise.
        """
        query = select(BnplInstallment).where(BnplInstallment.id == id)
        result = await self.session.execute(query)

        return result.scalar_one_or_none()

    async def get_all(
        self,
        filters: Optional[BnplInstallmentFilters] = None,
    ) -> Sequence[BnplInstallment]:
        """List BNPL installments with optional filters.

        Args:
            filters: BnplInstallmentFilters schema.

        Returns:
            Sequence[BnplInstallment]: A sequence of BnplInstallment instances matching the given filters.
        """
        query = select(BnplInstallment)

        filter_map = {
            'plan_id': lambda v: query.where(BnplInstallment.plan_id == v),
            'status': lambda v: query.where(BnplInstallment.status == v),
            'amount_cents_min': lambda v: query.where(BnplInstallment.amount_cents >= v),
            'amount_cents_max': lambda v: query.where(BnplInstallment.amount_cents <= v),
            'due_after': lambda v: query.where(BnplInstallment.due_date >= v),
            'due_before': lambda v: query.where(BnplInstallment.due_date <= v),
            'created_after': lambda v: query.where(BnplInstallment.created_at >= v),
            'created_before': lambda v: query.where(BnplInstallment.created_at <= v),
        }

        if filters is not None:
            for field, value in filters.model_dump(exclude_unset=True).items():
                if value is not None:
                    query = filter_map[field](value)

        result = await self.session.execute(query)

        return result.scalars().all()

    async def update(self, id: uuid.UUID, data: BnplInstallmentUpdate) -> Optional[BnplInstallment]:
        """Partially update a BNPL installment by its primary key.

        Args:
            id: UUID of the installment to update.
            data: BnplInstallmentUpdate schema.

        Returns:
            Optional[BnplInstallment]: The updated BnplInstallment instance.

        Raises:
            BnplInstallmentNotFoundError: If no installment exists with the given id.
            BnplInstallmentUpdateError: If the database operation fails.
        """
        try:
            instance = await self.get_by_id(id)
            if instance is None:
                raise BnplInstallmentNotFoundError(f"BnplInstallment '{id}' not found")

            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(instance, field, value)

            await self.session.flush()
            await self.session.refresh(instance)

            return instance
        except BnplInstallmentNotFoundError:
            raise
        except Exception as e:
            raise BnplInstallmentUpdateError(f"Failed to update BnplInstallment '{id}': {e}") from e

    async def delete(self, id: uuid.UUID) -> bool:
        """Delete a BNPL installment by its primary key.

        Args:
            id: UUID of the installment to delete.

        Returns:
            bool: True if the record was successfully deleted.

        Raises:
            BnplInstallmentNotFoundError: If no installment exists with the given id.
            BnplInstallmentDeleteError: If the database operation fails.
        """
        try:
            instance = await self.get_by_id(id)
            if instance is None:
                raise BnplInstallmentNotFoundError(str(id))

            await self.session.delete(instance)
            await self.session.flush()

            return True
        except BnplInstallmentNotFoundError:
            raise
        except Exception as e:
            raise BnplInstallmentDeleteError(f"Failed to delete BnplInstallment '{id}': {e}") from e
