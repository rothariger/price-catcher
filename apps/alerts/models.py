import uuid
from django.db import models
from django.conf import settings


class Alert(models.Model):
    # Usuario con cuenta (opcional — puede ser None para alertas anónimas)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.CASCADE, related_name='alerts'
    )
    # Para alertas anónimas: solo email
    email = models.EmailField(blank=True, help_text='Requerido si no hay usuario registrado')

    # El producto canónico sobre el que se alerta (compara todos los supers)
    canonical_product = models.ForeignKey(
        'catalog.CanonicalProduct', null=True, blank=True, on_delete=models.CASCADE, related_name='alerts'
    )

    target_price = models.DecimalField(max_digits=10, decimal_places=2)

    # Token UUID para gestionar la alerta sin login (links en emails)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    is_active = models.BooleanField(default=True)
    triggered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'alerta'
        verbose_name_plural = 'alertas'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'canonical_product'],
                condition=models.Q(user__isnull=False),
                name='unique_user_canonical_alert',
            ),
            models.UniqueConstraint(
                fields=['email', 'canonical_product'],
                condition=models.Q(user__isnull=True),
                name='unique_email_canonical_alert',
            ),
        ]

    def __str__(self):
        who = self.user.username if self.user else self.email
        return f'{who} → {self.canonical_product} @ {self.target_price}€'

    def get_alert_email(self):
        """Devuelve el email al que enviar la notificación."""
        if self.user:
            return self.user.notification_email or self.user.email
        return self.email

