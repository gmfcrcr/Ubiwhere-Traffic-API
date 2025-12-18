from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from rest_framework import status
from .models import RoadSegment, SpeedReading, Sensor, Vehicle, VehiclePassage
from django.utils import timezone
from datetime import timedelta
import uuid

class IntegrationAPITestCase(APITestCase):
    """Testes de integração para verificar o fluxo completo"""
    
    def setUp(self):
        # Criar dados de teste completos
        self.admin_user = User.objects.create_superuser('admin', 'admin@test.com', 'admin123')
        
        # Criar segmentos
        self.segment1 = RoadSegment.objects.create(
            id=1,
            long_start=103.9460064,
            lat_start=30.75066046,
            long_end=103.9564943,
            lat_end=30.7450801,
            length=1179.21
        )
        
        # Criar sensor
        self.sensor = Sensor.objects.create(
            id=1,
            name="Gorgeous Flamingo",
            uuid="270e4cc0-d454-4b42-8682-80e87c3d163c"
        )
        
        # Criar leituras de teste
        SpeedReading.objects.create(
            road_segment=self.segment1,
            speed=15.5,
            timestamp=timezone.now() - timedelta(hours=2)
        )
        
        SpeedReading.objects.create(
            road_segment=self.segment1,
            speed=65.2,
            timestamp=timezone.now() - timedelta(hours=1)
        )

    def test_filter_segments_by_intensity(self):
        """Testar filtro de segmentos por intensidade"""
        # Adicionar mais segmentos com diferentes intensidades
        segment2 = RoadSegment.objects.create(
            long_start=104.0,
            lat_start=30.8,
            long_end=104.1,
            lat_end=30.7,
            length=1000
        )
        
        # Alta intensidade
        SpeedReading.objects.create(
            road_segment=segment2,
            speed=10,
            timestamp=timezone.now()
        )
        
        response = self.client.get('/api/road-segments/?intensity=high')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_vehicle_passages_last_24h(self):
        """Testar consulta de passagens nas últimas 24h"""
        vehicle = Vehicle.objects.create(license_plate='TEST123')
        
        # Passagem dentro de 24h
        VehiclePassage.objects.create(
            road_segment=self.segment1,
            vehicle=vehicle,
            sensor=self.sensor,
            timestamp=timezone.now() - timedelta(hours=12)
        )
        
        # Passagem fora de 24h
        VehiclePassage.objects.create(
            road_segment=self.segment1,
            vehicle=vehicle,
            sensor=self.sensor,
            timestamp=timezone.now() - timedelta(hours=25)
        )
        
        response = self.client.get('/api/vehicle-passages/?license_plate=TEST123')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_speed_intensity_calculation_edge_cases(self):
        """Testar cálculo de intensidade nos limites"""
        test_cases = [
            (20, 'high'),    # Limite superior alta
            (21, 'medium'),  # Limite inferior média
            (50, 'medium'),  # Limite superior média
            (51, 'low'),     # Limite inferior baixa
        ]
        
        for speed, expected_intensity in test_cases:
            reading = SpeedReading.objects.create(
                road_segment=self.segment1,
                speed=speed,
                timestamp=timezone.now()
            )
            self.assertEqual(reading.intensity, expected_intensity)