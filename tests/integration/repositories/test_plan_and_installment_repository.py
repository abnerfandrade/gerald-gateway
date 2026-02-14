import uuid
import pytest
from datetime import date

from app.repositories.bnpl_decision import BnplDecisionCreate
from app.repositories.bnpl_plan import BnplPlanCreate
from app.repositories.bnpl_plan.exceptions import BnplPlanNotFoundError
from app.repositories.bnpl_installment import (
    BnplInstallmentCreate,
    BnplInstallmentUpdate,
    BnplInstallmentFilters,
)
from app.repositories.bnpl_installment.exceptions import BnplInstallmentNotFoundError


@pytest.fixture
async def parent_decision(decision_repository):
    """Create a parent decision to satisfy FK constraints."""
    data = BnplDecisionCreate(
        user_id="user_plan",
        requested_cents=40000,
        approved=True,
        credit_limit_cents=60000,
        amount_granted_cents=40000,
    )
    return await decision_repository.create(data)


@pytest.fixture
async def parent_plan(plan_repository, parent_decision):
    """Create a parent plan to satisfy FK constraints for installments."""
    data = BnplPlanCreate(
        decision_id=parent_decision.id,
        user_id="user_plan",
        total_cents=40000,
    )
    return await plan_repository.create(data)


class TestPlanCreate:
    async def test_creates_plan(self, plan_repository, parent_decision):
        data = BnplPlanCreate(
            decision_id=parent_decision.id,
            user_id="user_plan",
            total_cents=40000,
        )

        result = await plan_repository.create(data)

        assert result.id is not None
        assert result.decision_id == parent_decision.id
        assert result.total_cents == 40000


class TestPlanGetById:
    async def test_returns_existing(self, plan_repository, parent_decision):
        data = BnplPlanCreate(
            decision_id=parent_decision.id,
            user_id="user_plan",
            total_cents=40000,
        )
        created = await plan_repository.create(data)

        found = await plan_repository.get_by_id(created.id)
        assert found is not None
        assert found.id == created.id

    async def test_returns_none_for_missing(self, plan_repository):
        result = await plan_repository.get_by_id(uuid.uuid4())
        assert result is None


class TestPlanDelete:
    async def test_deletes_existing(self, plan_repository, parent_decision):
        data = BnplPlanCreate(
            decision_id=parent_decision.id,
            user_id="user_plan",
            total_cents=40000,
        )
        created = await plan_repository.create(data)

        assert await plan_repository.delete(created.id) is True
        assert await plan_repository.get_by_id(created.id) is None

    async def test_not_found_raises(self, plan_repository):
        with pytest.raises(BnplPlanNotFoundError):
            await plan_repository.delete(uuid.uuid4())


class TestInstallmentCreate:
    async def test_creates_installment(self, installment_repository, parent_plan):
        data = BnplInstallmentCreate(
            plan_id=parent_plan.id,
            due_date=date(2025, 4, 15),
            amount_cents=10000,
        )

        result = await installment_repository.create(data)

        assert result.id is not None
        assert result.plan_id == parent_plan.id
        assert result.amount_cents == 10000
        assert result.status == "scheduled"

    async def test_creates_four_installments(self, installment_repository, parent_plan):
        for i in range(1, 5):
            data = BnplInstallmentCreate(
                plan_id=parent_plan.id,
                due_date=date(2025, 3 + i, 15),
                amount_cents=10000,
            )
            await installment_repository.create(data)

        filters = BnplInstallmentFilters(plan_id=parent_plan.id)
        result = await installment_repository.get_all(filters=filters)
        assert len(result) == 4


class TestInstallmentGetAll:
    async def test_filter_by_plan_id(self, installment_repository, parent_plan):
        data = BnplInstallmentCreate(
            plan_id=parent_plan.id,
            due_date=date(2025, 5, 1),
            amount_cents=10000,
        )
        await installment_repository.create(data)

        filters = BnplInstallmentFilters(plan_id=parent_plan.id)
        result = await installment_repository.get_all(filters=filters)
        assert len(result) == 1

    async def test_filter_by_status(self, installment_repository, parent_plan):
        data = BnplInstallmentCreate(
            plan_id=parent_plan.id,
            due_date=date(2025, 5, 1),
            amount_cents=10000,
            status="scheduled",
        )
        await installment_repository.create(data)

        filters = BnplInstallmentFilters(status="paid")
        result = await installment_repository.get_all(filters=filters)
        assert len(result) == 0


class TestInstallmentUpdate:
    async def test_update_status(self, installment_repository, parent_plan):
        data = BnplInstallmentCreate(
            plan_id=parent_plan.id,
            due_date=date(2025, 5, 1),
            amount_cents=10000,
        )
        created = await installment_repository.create(data)

        update = BnplInstallmentUpdate(status="paid")
        updated = await installment_repository.update(created.id, update)

        assert updated.status == "paid"

    async def test_not_found_raises(self, installment_repository):
        with pytest.raises(BnplInstallmentNotFoundError):
            await installment_repository.update(
                uuid.uuid4(),
                BnplInstallmentUpdate(status="paid"),
            )


class TestInstallmentDelete:
    async def test_deletes_existing(self, installment_repository, parent_plan):
        data = BnplInstallmentCreate(
            plan_id=parent_plan.id,
            due_date=date(2025, 5, 1),
            amount_cents=10000,
        )
        created = await installment_repository.create(data)

        assert await installment_repository.delete(created.id) is True
        assert await installment_repository.get_by_id(created.id) is None

    async def test_not_found_raises(self, installment_repository):
        with pytest.raises(BnplInstallmentNotFoundError):
            await installment_repository.delete(uuid.uuid4())
