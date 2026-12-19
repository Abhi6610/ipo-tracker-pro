from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.entities import IPO, Notification, UserAlert


def evaluate_alerts_for_ipo(db: Session, ipo: IPO) -> int:
    """Evaluates active user alerts whenever an IPO's GMP or subscription updates."""
    now = datetime.now(timezone.utc)
    alerts = (
        db.query(UserAlert)
        .filter(UserAlert.ipo_id == ipo.id, UserAlert.is_active.is_(True), UserAlert.is_triggered.is_(False))
        .all()
    )
    triggered_count = 0
    for alert in alerts:
        matched = False
        msg = ""
        if alert.alert_type == "GMP_ABOVE" and ipo.current_gmp is not None and ipo.current_gmp >= alert.threshold_value:
            matched = True
            msg = f"Unofficial GMP for {ipo.ipo_name} crossed ₹{alert.threshold_value:.0f} (now ₹{ipo.current_gmp:.0f}). Unofficial & speculative."
        elif alert.alert_type == "GMP_BELOW" and ipo.current_gmp is not None and ipo.current_gmp <= alert.threshold_value:
            matched = True
            msg = f"Unofficial GMP for {ipo.ipo_name} dropped to ₹{ipo.current_gmp:.0f} (threshold ₹{alert.threshold_value:.0f})."
        elif alert.alert_type == "SUB_ABOVE" and ipo.total_subscription is not None and ipo.total_subscription >= alert.threshold_value:
            matched = True
            msg = f"Subscription for {ipo.ipo_name} reached {ipo.total_subscription:.2f}x (threshold {alert.threshold_value:.2f}x)."

        if matched:
            alert.is_triggered = True
            alert.triggered_at = now
            db.add(
                Notification(
                    user_id=alert.user_id,
                    ipo_id=ipo.id,
                    notification_type="GMP_CHANGED" if "GMP" in alert.alert_type else "SUBSCRIPTION_UPDATED",
                    title=f"Alert Triggered: {ipo.ipo_name}",
                    message=msg,
                    severity="success" if alert.alert_type != "GMP_BELOW" else "warning",
                )
            )
            triggered_count += 1
    if triggered_count:
        db.commit()
    return triggered_count
