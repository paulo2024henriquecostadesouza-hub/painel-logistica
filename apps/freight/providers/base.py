from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal
from typing import List


@dataclass
class FreightOption:
    service_code: str
    service_name: str
    base_price: Decimal
    estimated_days: int
    raw_data: dict = field(default_factory=dict)


class FreightProvider(ABC):
    """Interface para cálculo de frete. Implemente para suportar novos transportadores."""

    @abstractmethod
    def calculate(
        self,
        origin_zip: str,
        destination_zip: str,
        weight_g: int,
        length_cm: int,
        width_cm: int,
        height_cm: int,
    ) -> List[FreightOption]:
        """Retorna lista de opções de frete com preço base (sem margem)."""
        ...
