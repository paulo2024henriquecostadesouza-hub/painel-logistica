from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass
class TrackingEventData:
    status_code: str
    description: str
    location: str
    event_datetime: datetime
    raw_data: dict = field(default_factory=dict)


class TrackingProvider(ABC):
    """Interface para rastreamento de encomendas."""

    @abstractmethod
    def get_events(self, tracking_code: str) -> List[TrackingEventData]:
        """Retorna eventos ordenados do mais recente para o mais antigo."""
        ...

    @abstractmethod
    def map_status(self, status_code: str) -> str:
        """Converte código do transportador para Shipment.Status interno."""
        ...
