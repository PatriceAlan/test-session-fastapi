from datetime import UTC, datetime

from sqlmodel import Field, Relationship, SQLModel


class EligibilitySession(SQLModel, table=True):
    __tablename__ = "eligibility_session"

    code: str = Field(primary_key=True, min_length=5, max_length=5)
    name: str = Field(min_length=3, max_length=255)
    date_created: datetime = Field(default_factory=lambda: datetime.now(UTC))

    sites: list["EligibilitySite"] = Relationship(
        back_populates="session",
        cascade_delete=True,
    )


class EligibilitySite(SQLModel, table=True):
    __tablename__ = "eligibility_site"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(min_length=3, max_length=255)

    street_number: str = Field(default="")
    street_name: str
    post_code: str
    city: str

    latitude: str
    longitude: str

    session_code: str = Field(
        foreign_key="eligibility_session.code",
        ondelete="CASCADE",
        index=True,
    )
    session: EligibilitySession | None = Relationship(back_populates="sites")