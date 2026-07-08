from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal


class PaymentProvider(ABC):
    """Interface que todo provider de pagamento deve implementar."""

    @abstractmethod
    def create_pix_charge(
        self,
        customer_name: str,
        customer_email: str,
        customer_cpf: str,
        amount: Decimal,
        description: str,
        due_date: date,
    ) -> dict:
        """Cria cobrança PIX e retorna dict com: id, qr_code, copy_paste."""
        ...

    @abstractmethod
    def validate_webhook_signature(self, request) -> bool:
        """Valida que o webhook veio do provider legítimo."""
        ...

    @abstractmethod
    def parse_webhook_event(self, payload: dict) -> tuple[str, str]:
        """Extrai (event_id, event_type) do payload do webhook."""
        ...
