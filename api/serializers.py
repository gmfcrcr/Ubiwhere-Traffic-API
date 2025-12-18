from rest_framework import serializers
from .models import RoadSegment, SpeedReading, Sensor, Vehicle, VehiclePassage
from django.contrib.auth.models import User

class RoadSegmentSerializer(serializers.ModelSerializer):
    total_readings = serializers.ReadOnlyField()

    class Meta:
        model = RoadSegment
        fields = '__all__'

class SpeedReadingSerializer(serializers.ModelSerializer):
    intensity = serializers.ReadOnlyField()

    class Meta:
        model = SpeedReading
        fields = '__all__'

    def validate_speed(self, value):
        if value < 0 or value > 200:
            raise serializers.ValidationError("Velocidade deve estar entre 0 e 200 km/h")
        return value

class SensorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sensor
        fields = '__all__'

class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = '__all__'

class VehiclePassageSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehiclePassage
        fields = '__all__'

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'is_staff']