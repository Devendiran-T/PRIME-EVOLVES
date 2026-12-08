"""Configurable jurisdiction-aware KYC document and compliance policy."""

from dataclasses import dataclass

from app.core.config import get_settings


@dataclass(frozen=True)
class IdentityDocumentPolicy:
    code: str
    label: str
    requires_front: bool
    requires_back: bool
    requires_expiry: bool
    requires_number: bool


@dataclass(frozen=True)
class AddressDocumentPolicy:
    code: str
    label: str
    max_age_days: int


@dataclass(frozen=True)
class JurisdictionKycPolicy:
    country: str
    supported: bool
    restricted_reason: str | None
    nationality_required: bool
    postal_code_required: bool
    address_max_age_days: int
    real_money_authorized: bool
    identity_documents: list[IdentityDocumentPolicy]
    address_documents: list[AddressDocumentPolicy]


def get_jurisdiction_policy(country: str | None) -> JurisdictionKycPolicy:
    """Resolve configurable KYC requirements for a given country."""
    settings = get_settings()
    normalized_country = (country or "United Kingdom").strip()
    restricted = {
        c.strip().lower()
        for c in settings.kyc_restricted_countries.split(",")
        if c.strip()
    }
    if normalized_country.lower() in restricted:
        return JurisdictionKycPolicy(
            country=normalized_country,
            supported=False,
            restricted_reason="Verification and real-money onboarding are restricted in this jurisdiction.",
            nationality_required=True,
            postal_code_required=True,
            address_max_age_days=settings.kyc_address_max_age_days,
            real_money_authorized=False,
            identity_documents=[],
            address_documents=[],
        )

    postal_optional_countries = {"united arab emirates", "uae"}
    postal_required = normalized_country.lower() not in postal_optional_countries

    identity_docs = [
        IdentityDocumentPolicy(
            code="PASSPORT",
            label="Passport",
            requires_front=True,
            requires_back=False,
            requires_expiry=True,
            requires_number=True,
        ),
        IdentityDocumentPolicy(
            code="NATIONAL_ID",
            label="National Identity Card",
            requires_front=True,
            requires_back=True,
            requires_expiry=True,
            requires_number=True,
        ),
        IdentityDocumentPolicy(
            code="DRIVING_LICENSE",
            label="Driving Licence",
            requires_front=True,
            requires_back=True,
            requires_expiry=True,
            requires_number=True,
        ),
    ]

    address_docs = [
        AddressDocumentPolicy(
            code="UTILITY_BILL",
            label="Utility Bill",
            max_age_days=settings.kyc_address_max_age_days,
        ),
        AddressDocumentPolicy(
            code="BANK_STATEMENT",
            label="Bank Statement",
            max_age_days=settings.kyc_address_max_age_days,
        ),
        AddressDocumentPolicy(
            code="GOV_CORRESPONDENCE",
            label="Official Government Correspondence",
            max_age_days=settings.kyc_address_max_age_days,
        ),
    ]

    return JurisdictionKycPolicy(
        country=normalized_country,
        supported=True,
        restricted_reason=None,
        nationality_required=True,
        postal_code_required=postal_required,
        address_max_age_days=settings.kyc_address_max_age_days,
        real_money_authorized=False,
        identity_documents=identity_docs,
        address_documents=address_docs,
    )
