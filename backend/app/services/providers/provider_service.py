"""Provider catalog and runtime status service."""

from app.integrations.providers.registry import ProviderRegistry
from app.repositories.provider_repository import ProviderRepository
from app.schemas.provider import ProviderOut, ProviderStatusOut


class ProviderService:
    """Coordinates database provider definitions and adapter runtime status."""

    def __init__(
        self, repository: ProviderRepository, registry: ProviderRegistry
    ) -> None:
        self.repository = repository
        self.registry = registry

    def list_providers(self) -> list[ProviderOut]:
        providers = self.repository.list_providers()
        return [ProviderOut.model_validate(p) for p in providers]

    def list_provider_statuses(self) -> list[ProviderStatusOut]:
        statuses = self.registry.list_statuses()
        return [
            ProviderStatusOut(
                code=s.code,
                name=s.name,
                category_scope=s.category_scope,
                market_type=s.market_type,
                status=s.status,
                connected=s.connected,
                last_heartbeat_at=s.last_heartbeat_at,
                last_error=s.last_error,
            )
            for s in statuses
        ]
