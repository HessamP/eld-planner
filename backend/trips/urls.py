from django.urls import path
from .views import TripPlanView, GeocodeView

urlpatterns = [
    path('plan-trip/', TripPlanView.as_view(), name='plan-trip'),
    path('geocode/', GeocodeView.as_view(), name='geocode'),
]
