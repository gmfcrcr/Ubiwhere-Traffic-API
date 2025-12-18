import csv
import os
from django.core.management.base import BaseCommand
from api.models import RoadSegment, SpeedReading, Sensor
from django.utils import timezone
from datetime import datetime

class Command(BaseCommand):
    help = 'Importa dados de tráfego dos arquivos CSV'

    def add_arguments(self, parser):
        parser.add_argument(
            '--segments',
            type=str,
            help='Caminho para o arquivo CSV de segmentos',
            default='data/traffic_speed.csv'
        )
        parser.add_argument(
            '--sensors',
            type=str,
            help='Caminho para o arquivo CSV de sensores',
            default='data/sensors.csv'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Iniciando importação de dados...'))

        # Importar sensores primeiro
        if options['sensors']:
            self.import_sensors(options['sensors'])

        # Importar segmentos e leituras
        if options['segments']:
            self.import_segments_and_readings(options['segments'])

        self.stdout.write(self.style.SUCCESS('Importação concluída!'))

    def import_sensors(self, file_path):
        """Importar dados dos sensores"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                count = 0

                for row in reader:
                    sensor, created = Sensor.objects.get_or_create(
                        id=int(row['id']),
                        defaults={
                            'name': row['name'],
                            'uuid': row['uuid']
                        }
                    )
                    if created:
                        count += 1

                self.stdout.write(
                    self.style.SUCCESS(f'{count} sensores importados com sucesso!')
                )
        except FileNotFoundError:
            self.stdout.write(
                self.style.WARNING(f'Arquivo {file_path} não encontrado. Pulando sensores...')
            )

    def import_segments_and_readings(self, file_path):
        """Importar segmentos de estrada e leituras de velocidade"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                segments_count = 0
                readings_count = 0

                for row in reader:
                    # Criar ou atualizar segmento
                    segment, created = RoadSegment.objects.get_or_create(
                        id=int(row['ID']),
                        defaults={
                            'long_start': float(row['Long_start']),
                            'lat_start': float(row['Lat_start']),
                            'long_end': float(row['Long_end']),
                            'lat_end': float(row['Lat_end']),
                            'length': float(row['Length'])
                        }
                    )

                    if created:
                        segments_count += 1

                    # Criar leitura de velocidade
                    reading = SpeedReading.objects.create(
                        road_segment=segment,
                        speed=float(row['Speed']),
                        timestamp=timezone.now()  # Usar timestamp atual para dados de exemplo
                    )
                    readings_count += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f'{segments_count} segmentos e {readings_count} leituras importados!'
                    )
                )
        except FileNotFoundError:
            self.stdout.write(
                self.style.ERROR(f'Arquivo {file_path} não encontrado!')
            )