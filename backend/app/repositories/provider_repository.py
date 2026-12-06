"""Data access repository for market providers."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.market import MarketProvider


class ProviderRepository:
    """Queries for configured market data providers."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_providers(self) -> list[MarketProvider]:
        stmt = select(MarketProvider).order_by(
            MarketProvider.priority.asc(), MarketProvider.id.asc()
        )
        return list(self.db.scalars(stmt).all())

    def get_by_code(self, code: str) -> MarketProvider | None:
        stmt = select(MarketProvider).where(MarketProvider.code == code)
        return self.db.scalar(stmt)
