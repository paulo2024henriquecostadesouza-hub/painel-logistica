import logging
from datetime import timedelta
from decimal import Decimal
from typing import List

from django.utils import timezone

from .models import FreightMargin, FreightQuote

logger = logging.getLogger(__name__)


class FreightService:

    @staticmethod
    def get_margin_for_user(user) -> FreightMargin | None:
        """
        Margem por prioridade: específica do usuário > global do tenant.
        Retorna None se nenhuma margem configurada (repasse o preço base).
        """
        return (
            FreightMargin.objects.filter(tenant=user.tenant, user=user, is_active=True).first()
            or FreightMargin.objects.filter(tenant=user.tenant, user__isnull=True, is_active=True).first()
        )

    @classmethod
    def calculate_quotes(
        cls,
        user,
        origin_zip: str,
        destination_zip: str,
        weight_kg: Decimal,
        length_cm: Decimal,
        width_cm: Decimal,
        height_cm: Decimal,
    ) -> List[FreightQuote]:
        """
        Consulta Correios, aplica margem e persiste as cotações.
        O base_price fica armazenado apenas internamente (nunca exposto ao cliente).
        """
        from .providers.correios import CorreiosFreightProvider

        provider = CorreiosFreightProvider()
        weight_g = int(weight_kg * 1000)

        raw_options = provider.calculate(
            origin_zip=origin_zip,
            destination_zip=destination_zip,
            weight_g=weight_g,
            length_cm=int(length_cm),
            width_cm=int(width_cm),
            height_cm=int(height_cm),
        )

        if not raw_options:
            logger.warning(
                'Nenhuma opção de frete retornada para %s → %s', origin_zip, destination_zip
            )
            return []

        margin = cls.get_margin_for_user(user)
        quotes = []

        for option in raw_options:
            if margin:
                final_price = margin.apply(option.base_price)
                margin_pct = margin.markup_percent
            else:
                final_price = option.base_price
                margin_pct = Decimal('0.00')

            quote = FreightQuote.objects.create(
                user=user,
                provider=FreightQuote.Provider.CORREIOS,
                service_code=option.service_code,
                origin_zip=origin_zip,
                destination_zip=destination_zip,
                weight_kg=weight_kg,
                length_cm=length_cm,
                width_cm=width_cm,
                height_cm=height_cm,
                base_price=option.base_price,
                margin_applied=margin_pct,
                final_price=final_price,
                estimated_days=option.estimated_days,
                expires_at=timezone.now() + timedelta(hours=2),
                raw_response=option.raw_data,
            )
            quotes.append(quote)
            logger.info(
                'FreightQuote criada: %s %s → %s R$%.2f (base R$%.2f margem %s%%)',
                option.service_name, origin_zip, destination_zip,
                final_price, option.base_price, margin_pct,
            )

        return quotes
