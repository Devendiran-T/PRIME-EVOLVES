"""Provider configuration, registry, health monitoring, and runtime status endpoints."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.integrations.providers.registry import get_provider_registry
from app.models.user import User
from app.repositories.provider_repository import ProviderRepository
from app.schemas.provider import ProviderOut, ProviderStatusOut
from app.schemas.provider_integration import (
    ProviderCreateRequest,
    ProviderHealthSummaryOut,
    ProviderRegistryDetailOut,
    ProviderUpdateRequest,
)
from app.services.providers.provider_architecture_service import (
    ProviderArchitectureService,
)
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


@router.get("/{provider_id}", response_model=ProviderRegistryDetailOut)
def get_provider_detail(
    provider_id: int,
    db: Session = Depends(get_db),
) -> ProviderRegistryDetailOut:
    """Return provider configuration metadata (never exposes secrets)."""
    return ProviderArchitectureService(db).get_provider(provider_id)


@router.get("/{provider_id}/health", response_model=ProviderHealthSummaryOut)
async def get_provider_health(
    provider_id: int,
    record: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> ProviderHealthSummaryOut:
    """Inspect separate market-data and execution health for a provider."""
    return await ProviderArchitectureService(db).inspect_provider_health(
        provider_id, record_log=record
    )


@router.post(
    "",
    response_model=ProviderRegistryDetailOut,
    status_code=status.HTTP_201_CREATED,
)
def register_provider(
    payload: ProviderCreateRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> ProviderRegistryDetailOut:
    """Admin-only provider registration."""
    return ProviderArchitectureService(db).register_provider(admin_user, payload)


@router.patch("/{provider_id}", response_model=ProviderRegistryDetailOut)
def update_provider(
    provider_id: int,
    payload: ProviderUpdateRequest,
    admin_user: User = Depends(require_roles("ADMIN", "SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> ProviderRegistryDetailOut:
    """Admin-only provider enable/disable and endpoint update."""
    return ProviderArchitectureService(db).update_provider(admin_user, provider_id, payload)
