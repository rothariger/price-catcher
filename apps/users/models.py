from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    notification_email = models.EmailField(blank=True)
    locale = models.CharField(max_length=10, default='es-ES')

    class Meta:
        verbose_name = 'usuario'
        verbose_name_plural = 'usuarios'

    def __str__(self):
        return self.username
