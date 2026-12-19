from datetime import date

from app.core.config import get_settings
from app.tests.conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, get_auth_headers


def test_health_and_security_headers(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"


def test_register_login_refresh_and_me(client):
    # Register new user
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.investor@example.com",
            "full_name": "Priya Nair",
            "password": "StrongPassword@123",
        },
    )
    assert reg.status_code == 201, reg.text
    tokens = reg.json()
    assert tokens["user"]["email"] == "new.investor@example.com"
    assert tokens["user"]["is_admin"] is False
    assert "password_hash" not in tokens["user"]

    # Duplicate email fails
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.investor@example.com",
            "full_name": "Priya Dup",
            "password": "StrongPassword@123",
        },
    )
    assert dup.status_code == 409

    # Login succeeds
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "new.investor@example.com", "password": "StrongPassword@123"},
    )
    assert login.status_code == 200

    # Bad password fails
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "new.investor@example.com", "password": "WrongPassword"},
    )
    assert bad.status_code == 401

    # /me requires valid token
    assert client.get("/api/v1/auth/me").status_code == 401
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["full_name"] == "Priya Nair"

    # Refresh token flow
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert ref.status_code == 200
    assert "access_token" in ref.json()


def test_user_data_isolation_and_pan_masking(client):
    settings = get_settings()
    demo_headers = get_auth_headers(client, TEST_USER_EMAIL, TEST_USER_PASSWORD)

    # Register second user
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "other.user@example.com", "full_name": "Other User", "password": "Password@999"},
    )
    other_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Demo user has seeded applicants with masked PANs & never exposes raw PAN
    demo_apps = client.get("/api/v1/applicants", headers=demo_headers).json()
    assert len(demo_apps) >= 1
    for ap in demo_apps:
        assert "****" in ap["pan_masked"]
        assert "pan_encrypted" not in ap
        assert "pan_hash" not in ap
        for dm in ap["demat_accounts"]:
            assert "*" in dm["demat_masked"]
            assert "demat_encrypted" not in dm
            assert "upi_id_encrypted" not in dm

    # Other user cannot see demo user's applicants or applications
    other_applicants = client.get("/api/v1/applicants", headers=other_headers).json()
    assert other_applicants == []
    other_applications = client.get("/api/v1/applications", headers=other_headers).json()
    assert other_applications["items"] == []


def test_duplicate_application_prevention_and_allotment_flow(client):
    settings = get_settings()
    headers = get_auth_headers(client, TEST_USER_EMAIL, TEST_USER_PASSWORD)

    ipos = client.get("/api/v1/ipos?status=UPCOMING", headers=headers).json()
    surya = ipos[0]
    applicants = client.get("/api/v1/applicants", headers=headers).json()
    ap = applicants[0]
    dm = ap["demat_accounts"][0]

    payload = {
        "ipo_id": surya["id"],
        "applicant_profile_id": ap["id"],
        "demat_account_id": dm["id"],
        "application_date": date.today().isoformat(),
        "investor_category": "RII",
        "lots": 1,
        "bid_price": surya["price_band_max"],
        "upi_mandate_status": "PENDING",
        "application_status": "SUBMITTED",
    }
    first = client.post("/api/v1/applications", json=payload, headers=headers)
    assert first.status_code == 201, first.text
    app_id = first.json()["id"]

    # Duplicate same applicant + same IPO + same category must be rejected
    dup = client.post("/api/v1/applications", json=payload, headers=headers)
    assert dup.status_code == 409

    # Different category without explicit override flag is also rejected
    diff_cat = dict(payload, investor_category="EMPLOYEE")
    dup2 = client.post("/api/v1/applications", json=diff_cat, headers=headers)
    assert dup2.status_code == 409

    # Different valid category WITH explicit override flag succeeds
    diff_cat_allowed = dict(payload, investor_category="EMPLOYEE", allow_multiple_categories=True)
    ok_emp = client.post("/api/v1/applications", json=diff_cat_allowed, headers=headers)
    assert ok_emp.status_code == 201

    # Allotment record auto-created; update it to ALLOTTED
    allots = client.get(f"/api/v1/allotments?ipo_id={surya['id']}", headers=headers).json()["items"]
    target = next(a for a in allots if a["application_id"] == app_id)
    upd = client.put(
        f"/api/v1/allotments/{target['id']}",
        json={
            "allotment_status": "ALLOTTED",
            "shares_allotted": surya["lot_size"],
            "registrar_ref": "TEST-REG-001",
        },
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["allotment_status"] == "ALLOTTED"
    assert upd.json()["amount_refunded"] == 0.0


def test_portfolio_crud_and_admin_authorization(client):
    settings = get_settings()
    user_headers = get_auth_headers(client, TEST_USER_EMAIL, TEST_USER_PASSWORD)
    admin_headers = get_auth_headers(client, settings.DEFAULT_ADMIN_EMAIL, settings.DEFAULT_ADMIN_PASSWORD)

    # Regular user cannot access admin endpoints
    assert client.get("/api/v1/admin/overview", headers=user_headers).status_code == 403
    # Admin can access overview & audit logs
    ov = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert ov.status_code == 200
    assert ov.json()["counts"]["ipos"] >= 1

    # Admin updates GMP -> triggers history + audit log
    ipos = client.get("/api/v1/ipos?status=UPCOMING", headers=admin_headers).json()
    surya = ipos[0]
    gmp_res = client.post(
        f"/api/v1/admin/ipos/{surya['id']}/gmp",
        json={"gmp_value": 115.0, "source": "ADMIN_MANUAL (Unofficial)"},
        headers=admin_headers,
    )
    assert gmp_res.status_code == 200
    assert gmp_res.json()["current_gmp"] == 115.0

    # Portfolio transaction CRUD
    tx = client.post(
        "/api/v1/portfolio/transactions",
        json={
            "ipo_id": surya["id"],
            "allotted_shares": 34,
            "sold_shares": 10,
            "issue_price": 442.0,
            "listing_price": 540.0,
            "selling_price": 550.0,
            "purchase_date": date.today().isoformat(),
            "brokerage": 20.0,
            "taxes_and_charges": 15.0,
        },
        headers=user_headers,
    )
    assert tx.status_code == 201, tx.text
    body = tx.json()
    assert body["remaining_shares"] == 24
    assert body["gross_pnl"] == 1080.0
    assert body["net_realized_pnl"] == 1045.0

    # Sold > allotted rejected
    bad_tx = client.post(
        "/api/v1/portfolio/transactions",
        json={
            "ipo_id": surya["id"],
            "allotted_shares": 10,
            "sold_shares": 20,
            "issue_price": 442.0,
            "purchase_date": date.today().isoformat(),
        },
        headers=user_headers,
    )
    assert bad_tx.status_code == 400

    # Delete transaction
    del_res = client.delete(f"/api/v1/portfolio/transactions/{body['id']}", headers=user_headers)
    assert del_res.status_code == 200


def test_dashboard_calendar_analytics_and_404(client):
    settings = get_settings()
    headers = get_auth_headers(client, TEST_USER_EMAIL, TEST_USER_PASSWORD)

    dash = client.get("/api/v1/dashboard/summary", headers=headers)
    assert dash.status_code == 200
    assert "cards" in dash.json()
    assert "market_status" in dash.json()

    cal = client.get("/api/v1/calendar")
    assert cal.status_code == 200
    assert len(cal.json()["events"]) > 0

    gmp = client.get("/api/v1/gmp")
    assert gmp.status_code == 200
    assert "unofficial" in gmp.json()["disclaimer"].lower()

    subs = client.get("/api/v1/subscriptions")
    assert subs.status_code == 200
    assert len(subs.json()["items"]) >= 1

    analytics = client.get("/api/v1/analytics", headers=headers)
    assert analytics.status_code == 200
    assert len(analytics.json()["applicant_stats"]) >= 1

    assert client.get("/api/v1/ipos/nonexistent-ipo-slug").status_code == 404


def test_cors_allows_deployed_frontend_and_blocks_unknown_origin(client):
    allowed_origin = "https://ipo-tracker-pro2.ab6869shek.workers.dev"
    preflight = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": allowed_origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("access-control-allow-origin") == allowed_origin

    blocked = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert blocked.status_code == 400
    assert "access-control-allow-origin" not in blocked.headers


def test_trackers_return_data_status_and_sort_non_null_first(client):
    gmp_res = client.get("/api/v1/gmp")
    assert gmp_res.status_code == 200
    gmp_body = gmp_res.json()
    assert "data_status" in gmp_body
    gmp_vals = [item["current_gmp"] for item in gmp_body["items"]]
    seen_none = False
    for v in gmp_vals:
        if v is None:
            seen_none = True
        else:
            assert not seen_none, "Non-null GMP items must appear before null GMP items"

    sub_res = client.get("/api/v1/subscriptions")
    assert sub_res.status_code == 200
    sub_body = sub_res.json()
    assert "data_status" in sub_body
    sub_vals = [item["total_subscription"] for item in sub_body["items"]]
    seen_none = False
    for v in sub_vals:
        if v is None:
            seen_none = True
        else:
            assert not seen_none, "Non-null subscription items must appear before null items"
