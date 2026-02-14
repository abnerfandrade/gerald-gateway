
from fastapi import Depends

from app.services.risk_scoring.service import RiskScoringService
from app.services.bank_api.service import BankApiService


def get_risk_scoring_service(
    bank_api: BankApiService = Depends(),
) -> RiskScoringService:
    return RiskScoringService(bank_service=bank_api)
