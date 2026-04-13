from django.db import models


class PriceSnapshot(models.Model):
    product = models.ForeignKey(
        'catalog.Product', on_delete=models.CASCADE, related_name='price_snapshots'
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    currency = models.CharField(max_length=3, default='EUR')
    is_on_offer = models.BooleanField(default=False)
    offer_description = models.CharField(max_length=300, blank=True)
    captured_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'snapshot de precio'
        verbose_name_plural = 'snapshots de precio'
        ordering = ['-captured_at']
        indexes = [
            models.Index(fields=['product', '-captured_at']),
        ]

    def __str__(self):
        return f'{self.product} — {self.price}€ @ {self.captured_at:%Y-%m-%d}'
