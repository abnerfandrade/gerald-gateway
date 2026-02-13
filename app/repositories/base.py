import uuid
from abc import ABC, abstractmethod
from typing import Generic, Optional, Sequence, Type, TypeVar

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import Base

ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)
FiltersSchemaType = TypeVar("FiltersSchemaType", bound=BaseModel)


class BaseRepository(
    ABC,
    Generic[ModelType, CreateSchemaType, UpdateSchemaType, FiltersSchemaType],
):
    """Abstract base class for all repositories."""

    model: Type[ModelType]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @abstractmethod
    async def create(self, data: CreateSchemaType) -> ModelType: ...

    @abstractmethod
    async def get_by_id(self, id: uuid.UUID) -> Optional[ModelType]: ...

    @abstractmethod
    async def get_all(
        self,
        filters: Optional[FiltersSchemaType] = None,
    ) -> Sequence[ModelType]: ...

    @abstractmethod
    async def update(self, id: uuid.UUID, data: UpdateSchemaType) -> Optional[ModelType]: ...

    @abstractmethod
    async def delete(self, id: uuid.UUID) -> bool: ...
