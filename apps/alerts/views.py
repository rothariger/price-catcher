from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from .models import Alert
from .serializers import AlertSerializer, AnonymousAlertSerializer, AlertManageSerializer


class AlertListCreateView(generics.ListCreateAPIView):
    """Alertas para usuarios con cuenta (JWT requerido)."""
    serializer_class = AlertSerializer

    def get_queryset(self):
        return Alert.objects.filter(user=self.request.user).select_related('canonical_product')


class AlertDestroyView(generics.DestroyAPIView):
    serializer_class = AlertSerializer

    def get_queryset(self):
        return Alert.objects.filter(user=self.request.user)


class AnonymousAlertCreateView(generics.CreateAPIView):
    """
    POST /api/alerts/anonymous/
    Crea una alerta sin necesidad de cuenta. Solo email + canonical_product + target_price.
    """
    serializer_class = AnonymousAlertSerializer
    permission_classes = (AllowAny,)

    def get_serializer_context(self):
        return {'request': self.request}


class AlertManageView(APIView):
    """
    GET /api/alerts/manage/{token}/
    Devuelve los datos de una alerta por su token (para el link del email).
    """
    permission_classes = (AllowAny,)

    def get(self, request, token):
        try:
            alert = Alert.objects.select_related('canonical_product').get(token=token)
        except Alert.DoesNotExist:
            return Response({'detail': 'Alerta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = AlertManageSerializer(alert)
        return Response(serializer.data)


class AlertCancelView(APIView):
    """
    DELETE /api/alerts/cancel/{token}/
    Cancela (desactiva) una alerta por su token. No requiere login.
    """
    permission_classes = (AllowAny,)

    def delete(self, request, token):
        try:
            alert = Alert.objects.get(token=token)
        except Alert.DoesNotExist:
            return Response({'detail': 'Alerta no encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        alert.is_active = False
        alert.save(update_fields=['is_active'])
        return Response({'detail': 'Alerta cancelada correctamente.'}, status=status.HTTP_200_OK)

