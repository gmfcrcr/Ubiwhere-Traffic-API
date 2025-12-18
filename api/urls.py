from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RoadSegmentViewSet, SpeedReadingViewSet, 
    SensorViewSet, VehicleViewSet, VehiclePassageViewSet
)

router = DefaultRouter()
router.register(r'road-segments', RoadSegmentViewSet)
router.register(r'speed-readings', SpeedReadingViewSet)
router.register(r'sensors', SensorViewSet)
router.register(r'vehicles', VehicleViewSet)
router.register(r'vehicle-passages', VehiclePassageViewSet)

urlpatterns = [
    path('', include(router.urls)),
]