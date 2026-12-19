import os
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["ENVIRONMENT"] = "test"
os.environ["SYNC_ENABLED"] = "false"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.security import (
    encrypt_sensitive_field,
    hash_identifier_for_uniqueness,
    hash_password,
    mask_demat,
    mask_pan,
    mask_upi,
)
from app.database.bootstrap import bootstrap_reference_data
from app.database.session import Base, get_db
from app.main import app
from app.models.entities import ApplicantProfile, Broker, DematAccount, IPO, User


TEST_USER_EMAIL = "test.investor@example.com"
TEST_USER_PASSWORD = "TestPassword@123"


def _seed_test_only_fixtures(db):
    """Test-only fixtures for isolated pytest runs. NEVER imported in production."""
    bootstrap_reference_data(db)
    today = date.today()
    u = User(
        email=TEST_USER_EMAIL,
        full_name="Test Investor",
        password_hash=hash_password(TEST_USER_PASSWORD),
        is_active=True,
        is_verified=True,
    )
    db.add(u)
    db.flush()

    ap = ApplicantProfile(
        user_id=u.id,
        full_name="Test Applicant",
        relationship_label="Self",
        pan_masked=mask_pan("ABCDE1234F"),
        pan_hash=hash_identifier_for_uniqueness("ABCDE1234F"),
        pan_encrypted=encrypt_sensitive_field("ABCDE1234F"),
        is_active=True,
    )
    db.add(ap)
    db.flush()

    br = db.query(Broker).first()
    db.add(
        DematAccount(
            user_id=u.id,
            applicant_profile_id=ap.id,
            broker_id=br.id if br else None,
            broker_name=br.name if br else "Zerodha",
            depository_type="CDSL",
            demat_masked=mask_demat("1208160012345678"),
            demat_hash=hash_identifier_for_uniqueness("1208160012345678"),
            upi_id_masked=mask_upi("test@okaxis"),
            is_primary=True,
            is_active=True,
        )
    )

    # Insert test IPO fixture
    db.add(
        IPO(
            slug="test-unit-ipo",
            company_name="UnitTest Corp Ltd.",
            ipo_name="UnitTest Corp IPO",
            logo_initials="UT",
            logo_color="#2563EB",
            category="MAINBOARD",
            status="UPCOMING",
            industry="Testing",
            description="Isolated pytest fixture IPO",
            price_band_min=420.0,
            price_band_max=442.0,
            lot_size=34,
            min_investment=15028.0,
            open_date=today + timedelta(days=2),
            close_date=today + timedelta(days=4),
            data_source="PYTEST_FIXTURE",
            is_demo_data=False,
        )
    )
    db.commit()


@pytest.fixture()
def test_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_pragma(conn, _rec):
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    db = TestingSessionLocal()
    _seed_test_only_fixtures(db)
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(test_db):
    def _override_get_db():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def get_auth_headers(client: TestClient, email: str, password: str) -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
