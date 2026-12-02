import uuid
from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class GatewayResult:
    success: bool
    gateway_ref: str
    transaction_status: str  # captured | authorized | failed
    order_payment_status: str  # paid | pending | failed
    masked_instrument: str
    message: str
    raw_response: Dict[str, Any]


def simulate_gateway_payment(
    *,
    method: str,
    amount: float,
    payment_details: Optional[Dict[str, Any]] = None,
    simulate_fail: bool = False,
) -> GatewayResult:
    """Simulate Payment Gateway (D5) authorization/capture across 5 payment methods."""
    details = payment_details or {}
    ref = f"PAYGW-{method.upper()}-{uuid.uuid4().hex[:8].upper()}"

    if method == "upi":
        vpa = str(details.get("upi_id") or "customer@okaxis").strip()
        masked = vpa
        should_fail = simulate_fail or vpa.lower().startswith("fail@")
        if should_fail:
            return GatewayResult(
                success=False,
                gateway_ref=ref,
                transaction_status="failed",
                order_payment_status="failed",
                masked_instrument=masked,
                message="UPI payment declined by issuing bank",
                raw_response={"vpa": vpa, "error_code": "UPI_DECLINED", "amount": amount},
            )
        return GatewayResult(
            success=True,
            gateway_ref=ref,
            transaction_status="captured",
            order_payment_status="paid",
            masked_instrument=masked,
            message="UPI payment authorized and captured",
            raw_response={"vpa": vpa, "rrn": uuid.uuid4().hex[:12].upper(), "amount": amount},
        )

    if method == "card":
        raw_num = str(details.get("card_number") or "4242").replace(" ", "")
        last4 = raw_num[-4:] if len(raw_num) >= 4 else "4242"
        network = str(details.get("network") or "VISA").upper()
        masked = f"{network} **** {last4}"
        should_fail = simulate_fail or last4 == "0000"
        if should_fail:
            return GatewayResult(
                success=False,
                gateway_ref=ref,
                transaction_status="failed",
                order_payment_status="failed",
                masked_instrument=masked,
                message="Card authorization failed (declined by issuer)",
                raw_response={"masked": masked, "error_code": "CARD_DECLINED", "amount": amount},
            )
        return GatewayResult(
            success=True,
            gateway_ref=ref,
            transaction_status="captured",
            order_payment_status="paid",
            masked_instrument=masked,
            message="Card payment authorized and captured",
            raw_response={"masked": masked, "auth_code": uuid.uuid4().hex[:6].upper(), "amount": amount},
        )

    if method == "net_banking":
        bank = str(details.get("bank_name") or "HDFC NetBanking").strip()
        if simulate_fail or bank.lower() == "failbank":
            return GatewayResult(
                success=False,
                gateway_ref=ref,
                transaction_status="failed",
                order_payment_status="failed",
                masked_instrument=bank,
                message="Net Banking session timed out or declined",
                raw_response={"bank": bank, "error_code": "NB_TIMEOUT", "amount": amount},
            )
        return GatewayResult(
            success=True,
            gateway_ref=ref,
            transaction_status="captured",
            order_payment_status="paid",
            masked_instrument=bank,
            message="Net Banking payment verified",
            raw_response={"bank": bank, "txn_id": uuid.uuid4().hex[:10].upper(), "amount": amount},
        )

    if method == "wallet":
        wallet_name = str(details.get("wallet_provider") or "ShopPay Wallet").strip()
        if simulate_fail:
            return GatewayResult(
                success=False,
                gateway_ref=ref,
                transaction_status="failed",
                order_payment_status="failed",
                masked_instrument=wallet_name,
                message="Insufficient wallet balance",
                raw_response={"wallet": wallet_name, "error_code": "WALLET_LOW_BALANCE", "amount": amount},
            )
        return GatewayResult(
            success=True,
            gateway_ref=ref,
            transaction_status="captured",
            order_payment_status="paid",
            masked_instrument=wallet_name,
            message="Wallet payment completed",
            raw_response={"wallet": wallet_name, "amount": amount},
        )

    if method == "cod":
        if simulate_fail:
            return GatewayResult(
                success=False,
                gateway_ref=ref,
                transaction_status="failed",
                order_payment_status="failed",
                masked_instrument="Cash on Delivery",
                message="Cash on Delivery is unavailable for this request",
                raw_response={"error_code": "COD_UNAVAILABLE", "amount": amount},
            )
        return GatewayResult(
            success=True,
            gateway_ref=ref,
            transaction_status="authorized",
            order_payment_status="pending",
            masked_instrument="Cash on Delivery",
            message="Cash on Delivery confirmed; payment due upon delivery",
            raw_response={"mode": "cod", "collectible_amount": amount},
        )

    raise ValueError(f"Unsupported payment method: {method}")
