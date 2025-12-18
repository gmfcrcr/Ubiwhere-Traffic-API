# api/views.py (versão melhorada com docstrings completas)

from rest_framework import viewsets, permissions, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from datetime import timedelta

from .models import RoadSegment, SpeedReading, Sensor, Vehicle, VehiclePassage
from .serializers import (
    RoadSegmentSerializer, SpeedReadingSerializer, 
    SensorSerializer, VehicleSerializer, VehiclePassageSerializer
)
from .permissions import IsAdminOrReadOnly


class RoadSegmentViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gerir segmentos de estrada.
    
    ## Funcionalidades:
    - Listar todos os segmentos de estrada
    - Criar novos segmentos (apenas admin)
    - Filtrar por intensidade do tráfego (baseado no último registo)
    - Ver número total de leituras por segmento
    
    ## Permissões:
    - **GET**: Acesso público
    - **POST/PUT/DELETE**: Apenas administradores
    
    ## Filtros:
    - `intensity`: Filtra segmentos pela intensidade do último registo (low/medium/high)
    - `length`: Filtra por comprimento do segmento
    - `search`: Busca por ID do segmento
    
    ## Exemplos:
    
    ### Listar todos os segmentos:
    ```
    GET /api/road-segments/
    ```
    
    ### Filtrar por intensidade alta:
    ```
    GET /api/road-segments/?intensity=high
    ```
    
    ### Criar novo segmento (requer autenticação):
    ```
    POST /api/road-segments/
    {
        "long_start": 103.9460064,
        "lat_start": 30.75066046,
        "long_end": 103.9564943,
        "lat_end": 30.7450801,
        "length": 1179.21
    }
    ```
    """
    queryset = RoadSegment.objects.all()
    serializer_class = RoadSegmentSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['length']
    search_fields = ['id']

    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtrar por intensidade do último registo
        intensity = self.request.query_params.get('intensity')
        if intensity:
            queryset = queryset.filter(
                speedreadings__intensity=intensity
            ).distinct()
        
        return queryset


class SpeedReadingViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gerir leituras de velocidade.
    
    ## Funcionalidades:
    - Listar leituras com ordenação por data/velocidade
    - Criar novas leituras (apenas admin)
    - Filtrar por segmento de estrada e intensidade
    - Cálculo automático de intensidade baseado na velocidade
    
    ## Intensidade do Tráfego:
    - **Alta (high)**: ≤ 20 km/h
    - **Média (medium)**: > 20 e ≤ 50 km/h  
    - **Baixa (low)**: > 50 km/h
    
    ## Permissões:
    - **GET**: Acesso público
    - **POST/PUT/DELETE**: Apenas administradores
    
    ## Filtros:
    - `road_segment`: Filtra por ID do segmento
    - `intensity`: Filtra por intensidade (low/medium/high)
    - Ordenação por `speed` ou `timestamp`
    """
    queryset = SpeedReading.objects.all()
    serializer_class = SpeedReadingSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['road_segment', 'intensity']
    ordering_fields = ['speed', 'timestamp']
    ordering = ['-timestamp']


class VehiclePassageViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gerir passagens de veículos.
    
    ## Funcionalidades:
    - Listar passagens de veículos
    - Filtrar por matrícula (últimas 24 horas)
    - Endpoint especial para receber dados de sensores
    
    ## Permissões:
    - **GET**: Acesso público
    - **POST/PUT/DELETE**: Apenas administradores
    - **sensor_data**: Requer API Key
    
    ## Filtros:
    - `license_plate`: Filtra passagens por matrícula (últimas 24h)
    
    ## Endpoints Especiais:
    
    ### Enviar dados do sensor:
    ```
    POST /api/vehicle-passages/sensor_data/
    Headers:
        X-API-Key: 23231c7a-80a7-4810-93b3-98a18ecfbc42
    
    Body:
    {
        "road_segment": 1,
        "car_license_plate": "AA16AA",
        "timestamp": "2023-12-17T10:30:00Z",
        "sensor_uuid": "270e4cc0-d454-4b42-8682-80e87c3d163c"
    }
    ```
    
    ### Consultar passagens por matrícula:
    ```
    GET /api/vehicle-passages/?license_plate=AA16AA
    ```
    """
    queryset = VehiclePassage.objects.all()
    serializer_class = VehiclePassageSerializer
    permission_classes = [IsAdminOrReadOnly]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filtrar por matrícula se fornecida
        license_plate = self.request.query_params.get('license_plate')
        if license_plate:
            # Últimas 24 horas
            last_24h = timezone.now() - timedelta(hours=24)
            queryset = queryset.filter(
                vehicle__license_plate=license_plate,
                timestamp__gte=last_24h
            ).select_related('vehicle', 'sensor', 'road_segment')
        
        return queryset

    @action(detail=False, methods=['post'])
    def sensor_data(self, request):
        """
        Endpoint para receber dados dos sensores.
        
        Recebe dados de passagens de veículos dos sensores móveis.
        Requer autenticação via API Key no header X-API-Key.
        
        ## Headers Requeridos:
        - X-API-Key: 23231c7a-80a7-4810-93b3-98a18ecfbc42
        
        ## Body:
        {
            "road_segment": 1,
            "car_license_plate": "AA16AA",
            "timestamp": "2023-12-17T10:30:00Z",
            "sensor_uuid": "270e4cc0-d454-4b42-8682-80e87c3d163c"
        }
        
        ## Respostas:
        - 201: Dados recebidos com sucesso
        - 400: Dados inválidos
        - 401: API Key inválida
        - 404: Sensor ou segmento não encontrado
        - 500: Erro interno
        """
        api_key = request.headers.get('X-API-Key')
        
        if api_key != '23231c7a-80a7-4810-93b3-98a18ecfbc42':
            return Response(
                {'error': 'API key inválida'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # Processar dados do sensor
        data = request.data
        
        try:
            # Validar dados obrigatórios
            required_fields = ['road_segment', 'car_license_plate', 'timestamp', 'sensor_uuid']
            for field in required_fields:
                if field not in data:
                    return Response(
                        {'error': f'Campo obrigatório ausente: {field}'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Verificar se o sensor existe
            try:
                sensor = Sensor.objects.get(uuid=data['sensor_uuid'])
            except Sensor.DoesNotExist:
                return Response(
                    {'error': 'Sensor não encontrado'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Verificar se o segmento existe
            try:
                road_segment = RoadSegment.objects.get(id=data['road_segment'])
            except RoadSegment.DoesNotExist:
                return Response(
                    {'error': 'Segmento de estrada não encontrado'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Criar ou obter veículo
            vehicle, created = Vehicle.objects.get_or_create(
                license_plate=data['car_license_plate'],
                defaults={'first_seen': timezone.now()}
            )
            
            # Criar registo de passagem
            passage = VehiclePassage.objects.create(
                road_segment=road_segment,
                vehicle=vehicle,
                sensor=sensor,
                timestamp=data['timestamp']
            )
            
            # Atualizar última vez visto
            vehicle.last_seen = timezone.now()
            vehicle.save()
            
            return Response(
                {
                    'message': 'Dados recebidos com sucesso',
                    'passage_id': passage.id,
                    'vehicle_created': created
                },
                status=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            return Response(
                {'error': f'Erro ao processar dados: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SensorViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gerir sensores.
    
    ## Funcionalidades:
    - Listar sensores disponíveis
    - Criar/gerir sensores (apenas admin)
    
    ## Permissões:
    - **GET**: Acesso público
    - **POST/PUT/DELETE**: Apenas administradores
    """
    queryset = Sensor.objects.all()
    serializer_class = SensorSerializer
    permission_classes = [IsAdminOrReadOnly]


class VehicleViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gerir veículos.
    
    ## Funcionalidades:
    - Listar veículos registados
    - Ver detalhes de cada veículo
    
    ## Permissões:
    - **GET**: Acesso público
    - **POST/PUT/DELETE**: Apenas administradores
    """
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [IsAdminOrReadOnly]