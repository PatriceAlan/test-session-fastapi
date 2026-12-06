from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func
from sqlmodel import Session, col, select

from test_session_fastapi.config import settings
from test_session_fastapi.database import get_db
from test_session_fastapi.models import EligibilitySession, EligibilitySite
from test_session_fastapi.schemas import PaginatedResponse, SiteCreate, SiteRead

router = APIRouter(prefix="/sessions/{session_code}/sites", tags=["sites"])
DbSession = Annotated[Session, Depends(get_db)]


def get_session_or_404(session_code: str, db: Session) -> EligibilitySession:
    session = db.get(EligibilitySession, session_code)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_code}' introuvable.",
        )
    return session


@router.get("", response_model=PaginatedResponse[SiteRead])
def list_session_sites(
    session_code: str,
    db: DbSession,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> PaginatedResponse[SiteRead]:
    get_session_or_404(session_code, db)

    total = db.exec(
        select(func.count())
        .select_from(EligibilitySite)
        .where(EligibilitySite.session_code == session_code)
    ).one()
    sites = db.exec(
        select(EligibilitySite)
        .where(EligibilitySite.session_code == session_code)
        .order_by(col(EligibilitySite.id))
        .offset(offset)
        .limit(limit)
    ).all()

    items = [SiteRead.from_db(site) for site in sites]
    return PaginatedResponse(
        item_count=len(items),
        total_item_count=total,
        items=items,
    )


@router.post(
    "",
    response_model=SiteRead,
    status_code=status.HTTP_201_CREATED,
)
def create_session_site(
    session_code: str,
    payload: SiteCreate,
    db: DbSession,
) -> SiteRead:
    get_session_or_404(session_code, db)

    current_count = db.exec(
        select(func.count())
        .select_from(EligibilitySite)
        .where(EligibilitySite.session_code == session_code)
    ).one()
    if current_count >= settings.max_sites_per_session:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"La session '{session_code}' a atteint la limite maximale "
                f"de {settings.max_sites_per_session} sites."
            ),
        )

    site = EligibilitySite(
        name=payload.name,
        street_number=payload.address.street_number,
        street_name=payload.address.street_name,
        post_code=payload.address.post_code,
        city=payload.address.city,
        latitude=payload.coordinates.latitude,
        longitude=payload.coordinates.longitude,
        session_code=session_code,
    )
    db.add(site)
    db.commit()
    db.refresh(site)
    return SiteRead.from_db(site)


@router.delete("/{site_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session_site(
    session_code: str,
    site_id: int,
    db: DbSession,
) -> Response:
    get_session_or_404(session_code, db)

    site = db.exec(
        select(EligibilitySite).where(
            EligibilitySite.id == site_id,
            EligibilitySite.session_code == session_code,
        )
    ).first()
    if site is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Site #{site_id} introuvable dans la session '{session_code}'.",
        )

    db.delete(site)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)