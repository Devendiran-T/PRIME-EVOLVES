"""PRD 14 tests: Bonuses, promotions, promo codes, referrals, expiry, and isolation."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.models.user import User
from app.modules.promotions.models import (
    PromotionalCode,
    PromotionalLedgerEntry,
    PromotionalReward,
    PromotionCampaign,
)


def _register_and_login(client, db_session, email: str, password: str = "StrongPass123!") -> str:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "confirm_password": password,
            "full_name": "Promo Tester",
            "country": "US",
            "terms_accepted": True,
        },
    )
    assert reg.status_code in (200, 201), reg.text
    user = db_session.scalar(select(User).where(User.email == email))
    assert user is not None
    user.email_verified = True
    user.status = "ACTIVE"
    db_session.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_prd14_welcome_promo_and_wallet_separation(client, db_session):
    token = _register_and_login(client, db_session, "promo_welcome@example.com")

    promos = client.get("/api/v1/promotions", headers=_headers(token))
    assert promos.status_code == 200
    items = promos.json()
    welcome = next(p for p in items if p["campaign_code"] == "WELCOME_SANDBOX_100")

    # Activate welcome promotion
    act = client.post(f"/api/v1/promotions/{welcome['id']}/activate", headers=_headers(token))
    assert act.status_code == 201, act.text
    rwd = act.json()
    assert rwd["is_withdrawable"] is False
    assert rwd["environment"] == "SANDBOX"
    assert Decimal(str(rwd["reward_amount"])) == Decimal("100.00")

    # Duplicate claim prevented
    dup = client.post(f"/api/v1/promotions/{welcome['id']}/activate", headers=_headers(token))
    assert dup.status_code == 400

    # Bonus balance updated, while SandboxFundingWallet cash balance remains 0.00
    bal = client.get("/api/v1/promotions/bonus-balance", headers=_headers(token)).json()
    assert Decimal(str(bal["active_bonus_balance"])) == Decimal("100.00")
    assert bal["is_withdrawable"] is False
    assert bal["cash_balance_isolated"] is True

    sbx_cash = client.get("/api/v1/deposits/sandbox-wallet", headers=_headers(token)).json()
    assert Decimal(str(sbx_cash["available_balance"])) == Decimal("0.00")


def test_prd14_deposit_boost_and_promo_codes(client, db_session):
    token = _register_and_login(client, db_session, "promo_deposit@example.com")

    promos = client.get("/api/v1/promotions", headers=_headers(token)).json()
    boost = next(p for p in promos if p["campaign_code"] == "DEPOSIT_BOOST_25")

    # Fails before confirmed qualifying deposit
    pre = client.post(f"/api/v1/promotions/{boost['id']}/activate", headers=_headers(token))
    assert pre.status_code == 400

    # Complete a $200 sandbox deposit -> qualifies for 25% ($50.00)
    dep = client.post(
        "/api/v1/deposits/create",
        headers=_headers(token),
        json={"payment_method_code": "SANDBOX_CARD", "amount": 200, "currency": "USD"},
    ).json()
    client.post(
        "/api/v1/payments/sandbox/complete",
        headers=_headers(token),
        json={"deposit_reference": dep["deposit_reference"], "outcome": "SUCCEEDED"},
    )

    post = client.post(f"/api/v1/promotions/{boost['id']}/activate", headers=_headers(token))
    assert post.status_code == 201, post.text
    assert Decimal(str(post.json()["reward_amount"])) == Decimal("50.00")

    # Apply valid promo code case-insensitively
    code_ok = client.post(
        "/api/v1/promotions/codes/apply",
        headers=_headers(token),
        json={"code": "primewelcome"},
    )
    assert code_ok.status_code == 201, code_ok.text
    assert Decimal(str(code_ok.json()["reward_amount"])) == Decimal("50.00")

    # Duplicate code rejected
    code_dup = client.post(
        "/api/v1/promotions/codes/apply",
        headers=_headers(token),
        json={"code": "PRIMEWELCOME"},
    )
    assert code_dup.status_code == 400

    # Invalid code rejected
    assert client.post(
        "/api/v1/promotions/codes/apply",
        headers=_headers(token),
        json={"code": "NONEXISTENT999"},
    ).status_code == 404


def test_prd14_referrals_expiry_and_idor_security(client, db_session):
    token_referrer = _register_and_login(client, db_session, "ref_owner@example.com")
    token_friend = _register_and_login(client, db_session, "ref_friend@example.com")

    code_res = client.post("/api/v1/referrals/code", headers=_headers(token_referrer))
    assert code_res.status_code == 200
    ref_code = code_res.json()["referral_code"]

    # Self-referral rejected
    self_ref = client.post(
        "/api/v1/referrals/attribute",
        headers=_headers(token_referrer),
        json={"referral_code": ref_code},
    )
    assert self_ref.status_code == 400

    # Friend attributes cleanly -> QUALIFIED & $25.00 referral reward issued
    ok_attr = client.post(
        "/api/v1/referrals/attribute",
        headers=_headers(token_friend),
        json={"referral_code": ref_code},
    )
    assert ok_attr.status_code == 201, ok_attr.text
    assert ok_attr.json()["qualifying_status"] == "QUALIFIED"
    assert Decimal(str(ok_attr.json()["reward_amount"])) == Decimal("25.00")

    # Duplicate attribution prevented
    dup_attr = client.post(
        "/api/v1/referrals/attribute",
        headers=_headers(token_friend),
        json={"referral_code": ref_code},
    )
    assert dup_attr.status_code == 400

    # Referrer overview reflects stats
    ov = client.get("/api/v1/referrals/overview", headers=_headers(token_referrer)).json()
    assert ov["eligible_referrals"] == 1
    assert Decimal(str(ov["total_referral_rewards"])) == Decimal("25.00")

    # Apply promo code on friend, verify IDOR isolation, then test reward expiry sweep
    rwd = client.post(
        "/api/v1/promotions/codes/apply",
        headers=_headers(token_friend),
        json={"code": "SANDBOX50"},
    ).json()
    rwd_ref = rwd["reward_reference"]

    # Referrer cannot view friend's reward detail or progress
    assert client.get(f"/api/v1/promotions/rewards/{rwd_ref}", headers=_headers(token_referrer)).status_code == 404
    assert client.get(f"/api/v1/promotions/rewards/{rwd_ref}/progress", headers=_headers(token_referrer)).status_code == 404

    # Backdate expiry_at in DB and verify automatic expiry + EXPIRE ledger entry
    r_row = db_session.scalar(select(PromotionalReward).where(PromotionalReward.reward_reference == rwd_ref))
    assert r_row is not None
    r_row.expiry_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.commit()

    bal = client.get("/api/v1/promotions/bonus-balance", headers=_headers(token_friend)).json()
    assert Decimal(str(bal["active_bonus_balance"])) == Decimal("0.00")
    assert Decimal(str(bal["expired_bonus_balance"])) == Decimal("50.00")

    exp_entries = db_session.scalars(
        select(PromotionalLedgerEntry).where(
            PromotionalLedgerEntry.reward_id == r_row.id,
            PromotionalLedgerEntry.entry_type == "EXPIRE",
        )
    ).all()
    assert len(exp_entries) == 1
