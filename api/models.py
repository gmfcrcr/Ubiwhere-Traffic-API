from django.contrib.auth.models import User
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class RoadSegment(models.Model):
    """Segmento de estrada com coordenadas geográficas"""
    long_start = models.DecimalField(max_digits=10, decimal_places=7)
    lat_start = models.DecimalField(max_digits=10, decimal_places=7)
    long_end = models.DecimalField(max_digits=10, decimal_places=7)
    lat_end = models.DecimalField(max_digits=10, decimal_places=7)
    length = models.FloatField(help_text="Comprimento em metros")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Segmento {self.id}: ({self.lat_start}, {self.long_start}) -> ({self.lat_end}, {self.long_end})"

    @property
    def total_readings(self):
        return self.speedreadings.count()

class SpeedReading(models.Model):
    """Leitura de velocidade para um segmento"""
    TRAFFIC_INTENSITY_CHOICES = [
        ('low', 'Baixa'),
        ('medium', 'Média'), 
        ('high', 'Alta'),
    ]

    road_segment = models.ForeignKey(
        RoadSegment, 
        on_delete=models.CASCADE, 
        related_name='speedreadings'
    )
    speed = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(200)],
        help_text="Velocidade média em km/h"
    )
    intensity = models.CharField(
        max_length=10,
        choices=TRAFFIC_INTENSITY_CHOICES,
        blank=True
    )
    timestamp = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['road_segment', 'timestamp']),
        ]

    def save(self, *args, **kwargs):
        # Calcular intensidade automaticamente baseado na velocidade
        if self.speed <= 20:
            self.intensity = 'high'
        elif self.speed <= 50:
            self.intensity = 'medium'
        else:
            self.intensity = 'low'
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Leitura {self.id}: {self.speed} km/h em {self.timestamp}"

class Sensor(models.Model):
    """Sensor de tráfego móvel"""
    name = models.CharField(max_length=100)
    uuid = models.UUIDField(unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.uuid})"

class Vehicle(models.Model):
    """Veículo detectado pelos sensores"""
    license_plate = models.CharField(max_length=20, unique=True)
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.license_plate

class VehiclePassage(models.Model):
    """Passagem de veículo registada por sensor"""
    road_segment = models.ForeignKey(RoadSegment, on_delete=models.CASCADE)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE)
    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE)
    timestamp = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['vehicle', 'timestamp']),
            models.Index(fields=['road_segment', 'timestamp']),
        ]

    def __str__(self):
        return f"{self.vehicle} passou em {self.road_segment} às {self.timestamp}"