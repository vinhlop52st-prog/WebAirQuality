"""
Formatters - All data formatting logic is here
"""
import math
from datetime import datetime
import pandas as pd

class Formatter:
    """
    Formats data for API responses, ensuring truncation instead of rounding.
    """
    
    @staticmethod
    def format_pollutant_value(value, decimals=2):
        """
        ✅ TRUNCATE - KHÔNG làm tròn
        """
        if value is None or pd.isna(value):
            return 0.0
        
        try:
            val = float(value)
            # TRUNCATE: Cắt bỏ phần thập phân thừa, không làm tròn
            multiplier = 10 ** decimals
            truncated = math.floor(val * multiplier) / multiplier
            return truncated
        except (ValueError, TypeError):
            return 0.0
    
    @staticmethod
    def format_timestamp(timestamp):
        """
        Format timestamp to ISO string
        """
        if timestamp is None:
            return None
        
        if isinstance(timestamp, str):
            return timestamp
        
        if isinstance(timestamp, pd.Timestamp):
            return timestamp.isoformat()
        
        if isinstance(timestamp, datetime):
            return timestamp.isoformat()
        
        return str(timestamp)
    
    @staticmethod
    def format_current_data(row, aqi, level_info, health_desc):
        """
        Format current air quality data with TRUNCATION
        """
        return {
            'timestamp': Formatter.format_timestamp(row.get('timestamp')),
            'aqi': int(aqi),
            'level': level_info.get('label', 'Unknown'),
            'color': level_info.get('color', '#000000'),
            'health_description': health_desc,
            
            # ✅ TRUNCATE pollutants
            'pm25': Formatter.format_pollutant_value(row.get('pm25')),
            'pm10': Formatter.format_pollutant_value(row.get('pm10')),
            'o3': Formatter.format_pollutant_value(row.get('o3')),
            'no2': Formatter.format_pollutant_value(row.get('no2')),
            'so2': Formatter.format_pollutant_value(row.get('so2')),
            'co': Formatter.format_pollutant_value(row.get('co')),
            
            # Weather data
            'temp': Formatter.format_pollutant_value(row.get('temp')),
            'humidity': Formatter.format_pollutant_value(row.get('humidity')),
            'pressure': Formatter.format_pollutant_value(row.get('pressure')),
            'wind_speed': Formatter.format_pollutant_value(row.get('wind_speed'))
        }
    
    @staticmethod
    def format_historical_data(row):
        """
        Format historical data point with TRUNCATION
        """
        return {
            'timestamp': Formatter.format_timestamp(row.get('timestamp')),
            
            # ✅ TRUNCATE pollutants
            'pm25': Formatter.format_pollutant_value(row.get('pm25')),
            'pm10': Formatter.format_pollutant_value(row.get('pm10')),
            'o3': Formatter.format_pollutant_value(row.get('o3')),
            'no2': Formatter.format_pollutant_value(row.get('no2')),
            'so2': Formatter.format_pollutant_value(row.get('so2')),
            'co': Formatter.format_pollutant_value(row.get('co')),
            
            # Weather data
            'temp': Formatter.format_pollutant_value(row.get('temp')),
            'humidity': Formatter.format_pollutant_value(row.get('humidity')),
            'pressure': Formatter.format_pollutant_value(row.get('pressure')),
            'wind_speed': Formatter.format_pollutant_value(row.get('wind_speed'))
        }
    
    @staticmethod
    def format_forecast_data(timestamp, aqi, forecast_values):
        """
        Format forecast data point with TRUNCATION
        """
        # Format timestamp
        if isinstance(timestamp, str):
            try:
                timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            except:
                pass
        
        # Time display
        if isinstance(timestamp, datetime):
            time_display = timestamp.strftime('%H:%M')
            full_display = timestamp.strftime('%d/%m %H:%M')
        else:
            time_display = str(timestamp)
            full_display = str(timestamp)
        
        return {
            'timestamp': Formatter.format_timestamp(timestamp),
            'time_display': time_display,
            'full_display': full_display,
            'hour': time_display,
            'aqi': int(aqi),
            
            # ✅ TRUNCATE pollutants
            'pm25': Formatter.format_pollutant_value(forecast_values.get('pm25')),
            'pm10': Formatter.format_pollutant_value(forecast_values.get('pm10')),
            'o3': Formatter.format_pollutant_value(forecast_values.get('o3')),
            'no2': Formatter.format_pollutant_value(forecast_values.get('no2')),
            'so2': Formatter.format_pollutant_value(forecast_values.get('so2')),
            'co': Formatter.format_pollutant_value(forecast_values.get('co'))
        }