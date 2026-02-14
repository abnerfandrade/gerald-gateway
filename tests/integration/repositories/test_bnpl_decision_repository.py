import uuid
import pytest

from app.repositories.bnpl_decision import (
    BnplDecisionCreate,
    BnplDecisionUpdate,
    BnplDecisionFilters,
)
from app.repositories.bnpl_decision.exceptions import BnplDecisionNotFoundError


class TestCreate:
    async def test_creates_decision(self, decision_repository):
        data = BnplDecisionCreate(
            user_id="user_good",
            requested_cents=40000,
            approved=True,
            credit_limit_cents=60000,
            amount_granted_cents=40000,
            score_numeric=85.0,
            score_band=None,
            risk_factors={"risk_score": 85},
        )

        result = await decision_repository.create(data)

        assert result.id is not None
        assert result.user_id == "user_good"
        assert result.approved is True
        assert result.credit_limit_cents == 60000
        assert result.amount_granted_cents == 40000
        assert result.score_numeric == 85.0
        assert result.risk_factors == {"risk_score": 85}

    async def test_creates_declined_decision(self, decision_repository):
        data = BnplDecisionCreate(
            user_id="user_overdraft",
            requested_cents=50000,
            approved=False,
            credit_limit_cents=0,
            amount_granted_cents=0,
        )

        result = await decision_repository.create(data)

        assert result.approved is False
        assert result.credit_limit_cents == 0


class TestGetById:
    async def test_returns_existing(self, decision_repository):
        data = BnplDecisionCreate(
            user_id="user_test",
            requested_cents=30000,
            approved=True,
            credit_limit_cents=50000,
            amount_granted_cents=30000,
        )
        created = await decision_repository.create(data)

        found = await decision_repository.get_by_id(created.id)

        assert found is not None
        assert found.id == created.id

    async def test_returns_none_for_missing(self, decision_repository):
        result = await decision_repository.get_by_id(uuid.uuid4())
        assert result is None


class TestGetAll:
    async def test_returns_all(self, decision_repository):
        for i in range(3):
            data = BnplDecisionCreate(
                user_id=f"user_{i}",
                requested_cents=10000 * (i + 1),
                approved=True,
                credit_limit_cents=50000,
                amount_granted_cents=10000 * (i + 1),
            )
            await decision_repository.create(data)

        result = await decision_repository.get_all()
        assert len(result) == 3

    async def test_filter_by_user_id(self, decision_repository):
        for uid in ["alice", "alice", "bob"]:
            data = BnplDecisionCreate(
                user_id=uid,
                requested_cents=10000,
                approved=True,
                credit_limit_cents=20000,
                amount_granted_cents=10000,
            )
            await decision_repository.create(data)

        filters = BnplDecisionFilters(user_id="alice")
        result = await decision_repository.get_all(filters=filters)
        assert len(result) == 2
        assert all(r.user_id == "alice" for r in result)

    async def test_empty_result(self, decision_repository):
        result = await decision_repository.get_all()
        assert len(result) == 0


class TestUpdate:
    async def test_updates_fields(self, decision_repository):
        data = BnplDecisionCreate(
            user_id="user_test",
            requested_cents=30000,
            approved=False,
            credit_limit_cents=0,
            amount_granted_cents=0,
        )
        created = await decision_repository.create(data)

        update = BnplDecisionUpdate(approved=True, credit_limit_cents=20000)
        updated = await decision_repository.update(created.id, update)

        assert updated.approved is True
        assert updated.credit_limit_cents == 20000

    async def test_not_found_raises(self, decision_repository):
        update = BnplDecisionUpdate(approved=True)

        with pytest.raises(BnplDecisionNotFoundError):
            await decision_repository.update(uuid.uuid4(), update)


class TestDelete:
    async def test_deletes_existing(self, decision_repository):
        data = BnplDecisionCreate(
            user_id="user_del",
            requested_cents=10000,
            approved=True,
            credit_limit_cents=20000,
            amount_granted_cents=10000,
        )
        created = await decision_repository.create(data)

        result = await decision_repository.delete(created.id)
        assert result is True

        found = await decision_repository.get_by_id(created.id)
        assert found is None

    async def test_not_found_raises(self, decision_repository):
        with pytest.raises(BnplDecisionNotFoundError):
            await decision_repository.delete(uuid.uuid4())
