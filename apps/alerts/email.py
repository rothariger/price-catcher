"""
Servicio de email para alertas de precio.
Usa Resend (https://resend.com) — plan gratuito: 3000 emails/mes.

Configurar en .env:
  RESEND_API_KEY=re_xxxxxxxxxxxx
  EMAIL_FROM=Price Catcher <noreply@example.com>
  FRONTEND_URL=http://localhost:5173
"""
import logging
from decimal import Decimal

import resend
from decouple import config

logger = logging.getLogger(__name__)

resend.api_key = config('RESEND_API_KEY', default='')

FROM_EMAIL = config('EMAIL_FROM', default='Price Catcher <noreply@example.com>')
FRONTEND_URL = config('FRONTEND_URL', default='http://localhost:5173')


def _build_cancel_url(token: str) -> str:
    return f'{FRONTEND_URL}/alertas/cancelar/{token}'


def _build_product_url(canonical_id: int) -> str:
    return f'{FRONTEND_URL}/producto/{canonical_id}'


def _build_register_url() -> str:
    return f'{FRONTEND_URL}/registro'


def send_alert_triggered(alert, best_price: Decimal) -> bool:
    """
    Envía email al usuario/email de la alerta cuando el precio bajó del objetivo.
    Retorna True si el email se envió correctamente.
    """
    if not resend.api_key:
        logger.warning('RESEND_API_KEY no configurada. Email no enviado para alerta %s.', alert.pk)
        return False

    to_email = alert.get_alert_email()
    if not to_email:
        logger.warning('Alerta %s sin email de destino.', alert.pk)
        return False

    canonical = alert.canonical_product
    cancel_url = _build_cancel_url(str(alert.token))
    product_url = _build_product_url(canonical.pk)
    register_url = _build_register_url()

    subject = f'🎉 Bajada de precio: {canonical} ahora a {best_price}€'

    html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; color: #333;">

      <h2 style="color: #2d7a2d;">🎉 ¡Tu alerta de precio se ha activado!</h2>

      <p>El producto que estabas siguiendo ha bajado de precio:</p>

      <div style="background: #f5f5f5; border-left: 4px solid #2d7a2d; padding: 15px; margin: 20px 0; border-radius: 4px;">
        <h3 style="margin: 0 0 10px 0;">{canonical}</h3>
        <p style="margin: 5px 0;">
          <strong>Mejor precio actual:</strong>
          <span style="font-size: 1.4em; color: #2d7a2d; font-weight: bold;">{best_price}€</span>
        </p>
        <p style="margin: 5px 0; color: #777;">
          Tu objetivo era: {alert.target_price}€
        </p>
      </div>

      <p>
        <a href="{product_url}"
           style="display: inline-block; background: #2d7a2d; color: white; padding: 12px 24px;
                  text-decoration: none; border-radius: 4px; font-weight: bold;">
          Ver precios por supermercado →
        </a>
      </p>

      <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">

      <p style="font-size: 0.85em; color: #999;">
        Esta alerta se ha desactivado automáticamente.<br>
        ¿Quieres seguir siguiendo este producto?
        <a href="{product_url}" style="color: #2d7a2d;">Crea una nueva alerta</a>.<br><br>

        ¿No querías recibir este email?
        <a href="{cancel_url}" style="color: #999;">Cancelar esta alerta</a>.<br><br>

        ¿Quieres gestionar todas tus alertas en un solo lugar?
        <a href="{register_url}" style="color: #2d7a2d;">Crea una cuenta gratuita</a>.
      </p>

    </body>
    </html>
    """

    try:
        resend.Emails.send({
            'from': FROM_EMAIL,
            'to': [to_email],
            'subject': subject,
            'html': html,
        })
        logger.info('Email de alerta enviado a %s para %s', to_email, canonical)
        return True
    except Exception as exc:
        logger.error('Error enviando email de alerta %s a %s: %s', alert.pk, to_email, exc)
        return False


def send_alert_confirmation(alert) -> bool:
    """
    Envía email de confirmación cuando se crea una alerta anónima.
    """
    if not resend.api_key:
        return False

    to_email = alert.get_alert_email()
    if not to_email:
        return False

    canonical = alert.canonical_product
    cancel_url = _build_cancel_url(str(alert.token))
    product_url = _build_product_url(canonical.pk)

    subject = f'✅ Alerta creada: {canonical} a menos de {alert.target_price}€'

    html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; color: #333;">

      <h2>✅ Alerta de precio creada</h2>

      <p>Te avisaremos cuando el siguiente producto baje de tu precio objetivo:</p>

      <div style="background: #f5f5f5; border-left: 4px solid #4a90d9; padding: 15px; margin: 20px 0; border-radius: 4px;">
        <h3 style="margin: 0 0 10px 0;">{canonical}</h3>
        <p style="margin: 5px 0;">
          <strong>Precio objetivo:</strong>
          <span style="font-size: 1.2em; color: #4a90d9; font-weight: bold;">{alert.target_price}€</span>
        </p>
      </div>

      <p>
        <a href="{product_url}"
           style="display: inline-block; background: #4a90d9; color: white; padding: 12px 24px;
                  text-decoration: none; border-radius: 4px; font-weight: bold;">
          Ver precios actuales →
        </a>
      </p>

      <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">

      <p style="font-size: 0.85em; color: #999;">
        Si no creaste esta alerta, puedes
        <a href="{cancel_url}" style="color: #999;">cancelarla aquí</a>.
      </p>

    </body>
    </html>
    """

    try:
        resend.Emails.send({
            'from': FROM_EMAIL,
            'to': [to_email],
            'subject': subject,
            'html': html,
        })
        return True
    except Exception as exc:
        logger.error('Error enviando confirmación de alerta %s: %s', alert.pk, exc)
        return False
