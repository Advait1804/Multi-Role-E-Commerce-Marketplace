"""Payment gateway interface and mock payment service implementation."""

import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from app.utils.constants import PaymentStatus


@dataclass
class PaymentResult:
    """Standardized result returned by payment gateways."""

    success: bool
    transaction_reference: str
    status: str
    amount_paise: int
    provider: str
    gateway_response: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None


class PaymentGatewayInterface(ABC):
    """Abstract payment gateway interface."""

    @abstractmethod
    def process_payment(
        self,
        order_id: int,
        amount_paise: int,
        payment_method: str = "card",
        mock_status: str = "success",
    ) -> PaymentResult:
        """Process payment authorization and settlement.

        :param order_id: Identifier of the order being paid.
        :param amount_paise: Transaction amount in integer paise.
        :param payment_method: Payment method token/string (e.g., 'card', 'upi').
        :param mock_status: Simulation directive ('success' or 'failure'/'failed').
        :return: Standardized PaymentResult object.
        """
        pass


class MockPaymentService(PaymentGatewayInterface):
    """Mock payment service simulating synchronous payment settlement."""

    PROVIDER_NAME = "mock_gateway"

    def process_payment(
        self,
        order_id: int,
        amount_paise: int,
        payment_method: str = "card",
        mock_status: str = "success",
    ) -> PaymentResult:
        """Process mock payment based on mock_status directive."""
        timestamp = int(time.time())
        unique_suffix = uuid.uuid4().hex[:8].upper()
        tx_ref = f"TX-MOCK-{timestamp}-{unique_suffix}"

        normalized_status = str(mock_status).strip().lower()
        if normalized_status in ("failed", "failure", "error"):
            return PaymentResult(
                success=False,
                transaction_reference=tx_ref,
                status=PaymentStatus.FAILED.value,
                amount_paise=amount_paise,
                provider=self.PROVIDER_NAME,
                gateway_response={
                    "order_id": order_id,
                    "simulated_error": "CARD_DECLINED",
                    "payment_method": payment_method,
                    "timestamp": timestamp,
                },
                error_message="Payment authorization declined by simulated gateway.",
            )

        return PaymentResult(
            success=True,
            transaction_reference=tx_ref,
            status=PaymentStatus.SUCCESS.value,
            amount_paise=amount_paise,
            provider=self.PROVIDER_NAME,
            gateway_response={
                "order_id": order_id,
                "status": "APPROVED",
                "payment_method": payment_method,
                "timestamp": timestamp,
            },
            error_message=None,
        )


# Global mock service instance
mock_payment_service = MockPaymentService()
