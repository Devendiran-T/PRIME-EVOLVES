"""Provider configuration and runtime status endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.integrations.providers.registry import get_provider_registry
from app.repositories.provider_repository import ProviderRepository
from app.schemas.provider import ProviderOut, ProviderStatusOut
from app.services.providers.provider_service import ProviderService

router = APIRouter(prefix="/providers", tags=["Providers"])


def get_provider_service(db: Session = Depends(get_db)) -> ProviderService:
    return ProviderService(ProviderRepository(db), get_provider_registry())


@router.get("", response_model=list[ProviderOut])
def list_providers(
    service: ProviderService = Depends(get_provider_service),
) -> list[ProviderOut]:
    """List configured market data providers (without credentials)."""
    return service.list_providers()


@router.get("/status", response_model=list[ProviderStatusOut])
def list_provider_statuses(
    service: ProviderService = Depends(get_provider_service),
) -> list[ProviderStatusOut]:
    """Return runtime health status for registered provider adapters."""
    return service.list_provider_statuses()
