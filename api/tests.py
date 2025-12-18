from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from rest_framework import status
from .models import RoadSegment, SpeedReading, Sensor, Vehicle, VehiclePassage
from django.utils import timezone
from datetime import timedelta
import uuid

class RoadSegmentAPITestCase(APITestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            'admin', 'admin@test.com', 'password123'
        )
        self.normal_user = User.objects.create_user(
            'normal', 'normal@test.com', 'password123'
        )

        # Criar segmento de teste
        self.segment = RoadSegment.objects.create(
            long_start=103.9460064,
            lat_start=30.75066046,
            long_end=103.9564943,
            lat_end=30.7450801,
            length=1179.21
        )

    def test_list_segments_anonymous(self):
        """Testar listagem de segmentos por utilizador anónimo"""
        response = self.client.get('/api/road-segments/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_segment_admin(self):
        """Testar criação de segmento por admin"""
        self.client.force_authenticate(user=self.admin_user)
        data = {
            'long_start': 104.0,
            'lat_start': 30.8,
            'long_end': 104.1,
            'lat_end': 30.7,
            'length': 1000
        }
        response = self.client.post('/api/road-segments/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_segment_normal_user(self):
        """Testar criação de segmento por utilizador normal (deve falhar)"""
        self.client.force_authenticate(user=self.normal_user)
        data = {
            'long_start': 104.0,
            'lat_start': 30.8,
            'long_end': 104.1,
            'lat_end': 30.7,
            'length': 1000
        }
        response = self.client.post('/api/road-segments/', data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

class SpeedReadingAPITestCase(APITestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            'admin', 'admin@test.com', 'password123'
        )

        self.segment = RoadSegment.objects.create(
            long_start=103.9460064,
            lat_start=30.75066046,
            long_end=103.9564943,
            lat_end=30.7450801,
            length=1179.21
        )

    def test_speed_intensity_calculation(self):
        """Testar cálculo automático de intensidade"""
        # Testar alta intensidade (≤ 20 km/h)
        reading1 = SpeedReading.objects.create(
            road_segment=self.segment,
            speed=15,
            timestamp=timezone.now()
        )
        self.assertEqual(reading1.intensity, 'high')

        # Testar intensidade média (>20 e ≤50 km/h)
        reading2 = SpeedReading.objects.create(
            road_segment=self.segment,
            speed=35,
            timestamp=timezone.now()
        )
        self.assertEqual(reading2.intensity, 'medium')

        # Testar baixa intensidade (>50 km/h)
        reading3 = SpeedReading.objects.create(
            road_segment=self.segment,
            speed=60,
            timestamp=timezone.now()
        )
        self.assertEqual(reading3.intensity, 'low')

class SensorDataAPITestCase(APITestCase):
    def setUp(self):
        self.segment = RoadSegment.objects.create(
            long_start=103.9460064,
            lat_start=30.75066046,
            long_end=103.9564943,
            lat_end=30.7450801,
            length=1179.21
        )

        self.sensor = Sensor.objects.create(
            name="Test Sensor",
            uuid="270e4cc0-d454-4b42-8682-80e87c3d163c"
        )

    def test_sensor_data_with_valid_api_key(self):
        """Testar envio de dados do sensor com API key válida"""
        data = {
            'road_segment': self.segment.id,
            'car_license_plate': 'AA00AA',
            'timestamp': timezone.now().isoformat(),
            'sensor_uuid': str(self.sensor.uuid)
        }

        response = self.client.post(
            '/api/vehicle-passages/sensor_data/',
            data,
            HTTP_X_API_KEY='23231c7a-80a7-4810-93b3-98a18ecfbc42'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(VehiclePassage.objects.count(), 1)
        self.assertEqual(Vehicle.objects.count(), 1)

    def test_sensor_data_with_invalid_api_key(self):
        """Testar envio de dados do sensor com API key inválida"""
        data = {
            'road_segment': self.segment.id,
            'car_license_plate': 'AA00AA',
            'timestamp': timezone.now().isoformat(),
            'sensor_uuid': str(self.sensor.uuid)
        }

        response = self.client.post(
            '/api/vehicle-passages/sensor_data/',
            data,
            HTTP_X_API_KEY='invalid-key'
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_filter_by_license_plate_last_24h(self):
        """Testar filtro por matrícula nas últimas 24 horas"""
        vehicle = Vehicle.objects.create(license_plate='TEST123')

        # Criar passagem dentro das últimas 24 horas
        passage1 = VehiclePassage.objects.create(
            road_segment=self.segment,
            vehicle=vehicle,
            sensor=self.sensor,
            timestamp=timezone.now() - timedelta(hours=12)
        )

        # Criar passagem fora das últimas 24 horas
        passage2 = VehiclePassage.objects.create(
            road_segment=self.segment,
            vehicle=vehicle,
            sensor=self.sensor,
            timestamp=timezone.now() - timedelta(hours=25)
        )

        response = self.client.get(
            '/api/vehicle-passages/',
            {'license_plate': 'TEST123'}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)  # Apenas 1 dentro de 24h