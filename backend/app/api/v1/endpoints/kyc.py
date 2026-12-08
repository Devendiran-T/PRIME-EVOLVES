"""KYC verification workflow and private document upload endpoints."""

from datetime import date

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.kyc_repository import KycRepository
from app.repositories.user_repository import UserRepository
from app.schemas.kyc import (
    KycDocumentOut,
    KycPersonalDetailsRequest,
    KycRequirementsOut,
    KycStatusOut,
    KycSubmissionOut,
    KycSubmitRequest,
)
from app.services.kyc.kyc_service import KycService

router = APIRouter(prefix="/kyc", tags=["KYC Verification"])


def get_kyc_service(db: Session = Depends(get_db)) -> KycService:
    return KycService(KycRepository(db), UserRepository(db), AuditRepository(db))


@router.get("/status", response_model=KycStatusOut)
def get_kyc_status(
    current_user: User = Depends(get_current_user),
    service: KycService = Depends(get_kyc_service),
) -> KycStatusOut:
    """Retrieve overall KYC status, timeline, documents, and review feedback."""
    return service.get_status(current_user)


@router.get("/requirements", response_model=KycRequirementsOut)
def get_kyc_requirements(
    country: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: KycService = Depends(get_kyc_service),
) -> KycRequirementsOut:
    """Retrieve jurisdiction-configured KYC document requirements."""
    return service.get_requirements(current_user, country=country)


@router.post("/personal-details", response_model=KycStatusOut)
def save_personal_details(
    payload: KycPersonalDetailsRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: KycService = Depends(get_kyc_service),
) -> KycStatusOut:
    """Save or update Step 1 KYC personal details."""
    return service.save_personal_details(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )


@router.post("/documents", response_model=KycDocumentOut)
async def upload_kyc_document(
    request: Request,
    file: UploadFile = File(...),
    document_type: str = Form(...),
    document_category: str = Form(...),
    document_expiry_date: date | None = Form(default=None),
    document_issue_date: date | None = Form(default=None),
    issuing_country: str | None = Form(default=None),
    document_number: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    service: KycService = Depends(get_kyc_service),
) -> KycDocumentOut:
    """Upload and encrypt a KYC identity or address verification document."""
    raw = await file.read()
    return service.upload_document(
        current_user,
        file_bytes=raw,
        filename=file.filename or "document",
        declared_mime=file.content_type,
        document_type=document_type,
        document_category=document_category,
        document_expiry_date=document_expiry_date,
        document_issue_date=document_issue_date,
        issuing_country=issuing_country,
        document_number=document_number,
        ip_address=request.client.host if request.client else None,
    )


@router.get("/documents", response_model=list[KycDocumentOut])
def list_kyc_documents(
    current_user: User = Depends(get_current_user),
    service: KycService = Depends(get_kyc_service),
) -> list[KycDocumentOut]:
    """List documents uploaded by the authenticated user."""
    return service.list_documents(current_user)


@router.get("/documents/{document_id}/download")
def download_kyc_document(
    document_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: KycService = Depends(get_kyc_service),
) -> Response:
    """Download a decrypted KYC document (strict owner or admin authorization)."""
    content, mime_type, filename = service.download_document(
        current_user,
        document_id,
        ip_address=request.client.host if request.client else None,
    )
    return Response(
        content=content,
        media_type=mime_type,
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.delete("/documents/{document_id}")
def delete_kyc_document(
    document_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: KycService = Depends(get_kyc_service),
) -> dict[str, str]:
    """Remove an unsubmitted KYC document owned by the current user."""
    service.delete_document(
        current_user,
        document_id,
        ip_address=request.client.host if request.client else None,
    )
    return {"message": "Document removed."}


@router.post("/submit", response_model=KycStatusOut)
def submit_kyc_verification(
    payload: KycSubmitRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: KycService = Depends(get_kyc_service),
) -> KycStatusOut:
    """Validate completeness and submit KYC verification for review."""
    return service.submit_verification(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )


@router.get("/submissions", response_model=list[KycSubmissionOut])
def list_kyc_submissions(
    current_user: User = Depends(get_current_user),
    service: KycService = Depends(get_kyc_service),
) -> list[KycSubmissionOut]:
    """List submission history for the authenticated user."""
    return service.list_submissions(current_user)
