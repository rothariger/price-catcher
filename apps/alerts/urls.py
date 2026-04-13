from django.urls import path

from .views import (
    AlertListCreateView, AlertDestroyView,
    AnonymousAlertCreateView, AlertManageView, AlertCancelView,
)

urlpatterns = [
    # Usuarios con cuenta (JWT)
    path('', AlertListCreateView.as_view(), name='alert-list-create'),
    path('<int:pk>/', AlertDestroyView.as_view(), name='alert-destroy'),
    # Sin cuenta (por token)
    path('anonymous/', AnonymousAlertCreateView.as_view(), name='alert-anonymous-create'),
    path('manage/<uuid:token>/', AlertManageView.as_view(), name='alert-manage'),
    path('cancel/<uuid:token>/', AlertCancelView.as_view(), name='alert-cancel'),
]
