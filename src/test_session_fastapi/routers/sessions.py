import secrets
import string
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func
from sqlmodel import Session, col, select

from test_session_fastapi.database import get_db
from test_session_fastapi.models import EligibilitySession
from test_session_fastapi.schemas import (
    PaginatedResponse,
    SessionCreate,
    SessionRead,
)

router = APIRouter(prefix="/sessions", tags=["sessions"])
DbSession = Annotated[Session, Depends(get_db)]

CODE_ALPHABET = string.ascii_uppercase + string.digits
CODE_LENGTH = 5


def generate_unique_session_code(db: Session, max_attempts: int = 100) -> str:
    for _ in range(max_attempts):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if db.get(EligibilitySession, code) is None:
            return code
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Impossible de générer un code de session unique.",
    )


@router.get("", response_model=PaginatedResponse[SessionRead])
def list_sessions(
    db: DbSession,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> PaginatedResponse[SessionRead]:
    total = db.exec(
        select(func.count()).select_from(EligibilitySession)
    ).one()
    sessions = db.exec(
        select(EligibilitySession)
        .order_by(col(EligibilitySession.date_created).desc())
        .offset(offset)
        .limit(limit)
    ).all()

    items = [SessionRead.model_validate(s) for s in sessions]
    return PaginatedResponse(
        item_count=len(items),
        total_item_count=total,
        items=items,
    )


@router.post(
    "",
    response_model=SessionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_session(payload: SessionCreate, db: DbSession) -> SessionRead:
    session = EligibilitySession(
        code=generate_unique_session_code(db),
        name=payload.name,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return SessionRead.model_validate(session)


@router.get("/{session_code}", response_model=SessionRead)
def get_session(session_code: str, db: DbSession) -> SessionRead:
    session = db.get(EligibilitySession, session_code)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_code}' introuvable.",
        )
    return SessionRead.model_validate(session)


@router.delete("/{session_code}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_code: str, db: DbSession) -> Response:
    session = db.get(EligibilitySession, session_code)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_code}' introuvable.",
        )
    db.delete(session)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)