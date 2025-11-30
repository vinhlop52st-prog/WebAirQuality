"""
Data Handler Module - Xử lý và quản lý dữ liệu

Module này chịu trách nhiệm:
- Tải dữ liệu từ file CSV và JSON
- Xử lý, làm sạch dữ liệu
- Cung cấp các phương thức truy vấn dữ liệu
"""

import os
import json
import logging
import traceback
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from config import Config
from aqi_calculator import AQICalculator
from utils import Formatter

logger = logging.getLogger(__name__)


class DataHandler:
    """
    Lớp quản lý dữ liệu chất lượng không khí.
    
    Chức năng chính:
        - Tải và parse dữ liệu từ CSV
        - Tải thông tin trạm từ JSON
        - Cung cấp dữ liệu hiện tại, lịch sử
        - Tính toán thống kê tổng hợp
    
    Attributes:
        csv_path: Đường dẫn file CSV chứa dữ liệu
        stations_json_path: Đường dẫn file JSON chứa thông tin trạm
        df: DataFrame chứa dữ liệu đã xử lý
        stations: Danh sách thông tin các trạm quan trắc
    """
    
    # Tên các cột trong file CSV
    CSV_COLUMNS = [
        'timestamp', 'temp', 'humidity', 'precipitation', 'rain',
        'wind_speed', 'wind_dir', 'pressure', 'boundary_layer', 'pm10',
        'pm25', 'co', 'no2', 'so2', 'o3', 'location_id',
        'lat', 'lon'
    ]
    
    # Các cột số cần xử lý
    NUMERIC_COLUMNS = [
        'pm25', 'pm10', 'o3', 'no2', 'so2', 'co',
        'temp', 'humidity', 'pressure', 'wind_speed'
    ]
    
    # Các cột chất ô nhiễm
    POLLUTANT_COLUMNS = ['pm25', 'pm10', 'o3', 'no2', 'so2', 'co']
    
    def __init__(self, csv_path=None, stations_json_path=None):
        """
        Khởi tạo DataHandler.
        
        Args:
            csv_path: Đường dẫn file CSV (mặc định từ Config)
            stations_json_path: Đường dẫn file stations.json (mặc định từ Config)
        """
        self.csv_path = csv_path or Config.CSV_FILE_PATH
        self.stations_json_path = stations_json_path or Config.STATIONS_JSON_PATH
        self.df = None
        self.stations = None
        
        # Tải dữ liệu
        self.load_stations()
        self.load_data()
    
    ## Data Loading Methods ##
    
    def load_stations(self):
        """
        Tải thông tin các trạm quan trắc từ file JSON.
        
        Returns:
            bool: True nếu tải thành công, False nếu thất bại
        """
        try:
            if not os.path.exists(self.stations_json_path):
                logger.warning("File stations.json không tồn tại, sẽ trích xuất từ CSV")
                self.stations = None
                return False
            
            with open(self.stations_json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Xử lý các format JSON khác nhau
            if isinstance(data, dict) and 'stations' in data:
                self.stations = data['stations']
            elif isinstance(data, list):
                self.stations = data
            else:
                logger.warning("Format file stations.json không hợp lệ")
                self.stations = None
                return False
            
            logger.info(f"Đã tải {len(self.stations)} trạm từ stations.json")
            return True
            
        except Exception as e:
            logger.error(f"Lỗi khi tải stations.json: {e}")
            self.stations = None
            return False
    
    def load_data(self):
        """
        Tải và xử lý dữ liệu từ file CSV.
        
        Quá trình xử lý:
            1. Đọc file CSV
            2. Đặt tên cột
            3. Chuyển đổi kiểu dữ liệu
            4. Làm sạch dữ liệu không hợp lệ
            5. Sắp xếp theo thời gian
        
        Returns:
            bool: True nếu tải thành công, False nếu thất bại
        """
        try:
            # Kiểm tra file tồn tại
            if not os.path.exists(self.csv_path):
                logger.error(f"Không tìm thấy file CSV: {self.csv_path}")
                return False
            
            # Đọc CSV
            self.df = pd.read_csv(self.csv_path, header=None, on_bad_lines='skip')
            self.df.columns = self.CSV_COLUMNS
            
            # Xử lý timestamp
            self._process_timestamps()
            
            # Xử lý location_id
            self._process_location_ids()
            
            # Xử lý các cột số
            self._process_numeric_columns()
            
            # Sắp xếp theo thời gian
            self.df = self.df.sort_values('timestamp')
            
            logger.info(f"Đã tải {len(self.df):,} bản ghi từ CSV")
            return True
            
        except Exception as e:
            logger.error(f"Lỗi khi tải CSV: {e}")
            traceback.print_exc()
            return False
    
    def _process_timestamps(self):
        """Chuyển đổi và làm sạch cột timestamp"""
        self.df['timestamp'] = pd.to_datetime(
            self.df['timestamp'],
            format='mixed',
            errors='coerce'
        )
        
        # Xóa các dòng có timestamp không hợp lệ
        invalid_count = self.df['timestamp'].isna().sum()
        if invalid_count > 0:
            logger.warning(f"Loại bỏ {invalid_count} dòng có timestamp không hợp lệ")
            self.df = self.df.dropna(subset=['timestamp'])
    
    def _process_location_ids(self):
        """Chuyển đổi và làm sạch cột location_id"""
        self.df['location_id'] = pd.to_numeric(
            self.df['location_id'],
            errors='coerce'
        ).astype('Int64')
        
        self.df = self.df.dropna(subset=['location_id'])
    
    def _process_numeric_columns(self):
        """Chuyển đổi các cột số và xử lý giá trị âm"""
        for col in self.NUMERIC_COLUMNS:
            if col in self.df.columns:
                self.df[col] = pd.to_numeric(self.df[col], errors='coerce')
                # Đặt giá trị âm về 0
                self.df.loc[self.df[col] < 0, col] = 0
    
    ## Station Methods ##
    
    def get_stations(self):
        """
        Lấy danh sách các trạm quan trắc.
        
        Ưu tiên lấy từ file JSON, nếu không có thì trích xuất từ CSV.
        
        Returns:
            list: Danh sách các trạm với thông tin id, name, lat, lon
        """
        # Ưu tiên dùng data từ stations.json
        if self.stations:
            return [
                {
                    'id': station['id'],
                    'name': station['name'],
                    'lat': station['lat'],
                    'lon': station['lon']
                }
                for station in self.stations
            ]
        
        # Fallback: trích xuất từ CSV
        if self.df is None:
            return []
        
        stations = self.df.groupby('location_id').agg({
            'lat': 'first',
            'lon': 'first'
        }).reset_index()
        
        stations_list = []
        for _, row in stations.iterrows():
            loc_id = int(row['location_id'])
            stations_list.append({
                'id': loc_id,
                'name': Config.STATION_NAMES.get(loc_id, f"Trạm {loc_id}"),
                'lat': float(row['lat']),
                'lon': float(row['lon'])
            })
        
        return sorted(stations_list, key=lambda x: x['id'])
    
    ## Data Query Methods ##
    
    def get_latest_data(self, location_id=None):
        """
        Lấy dữ liệu mới nhất của một trạm hoặc trung bình tất cả.
        
        Args:
            location_id: ID trạm cần lấy, 'all' hoặc None để lấy trung bình
        
        Returns:
            dict: Dữ liệu đã format hoặc None nếu không có dữ liệu
        """
        if self.df is None:
            return None
        
        try:
            if location_id and location_id != 'all':
                # Lấy dữ liệu của một trạm cụ thể
                location_id_int = int(location_id)
                station_data = self.df[self.df['location_id'] == location_id_int]
                
                if station_data.empty:
                    return None
                
                latest = station_data.sort_values('timestamp', ascending=False).iloc[0]
            else:
                # Lấy trung bình tất cả trạm tại thời điểm mới nhất
                latest_time = self.df['timestamp'].max()
                latest_data = self.df[self.df['timestamp'] == latest_time]
                latest = latest_data.mean(numeric_only=True)
                latest['timestamp'] = latest_time
                latest['location_id'] = 'all'
            
            return self._format_current_data(latest)
            
        except Exception as e:
            logger.error(f"Lỗi trong get_latest_data: {e}")
            return None
    
    def get_historical_data(self, location_id=None, hours=24):
        """
        Lấy dữ liệu lịch sử trong khoảng thời gian.
        
        Args:
            location_id: ID trạm cần lấy, 'all' hoặc None để lấy trung bình
            hours: Số giờ cần lấy (tính từ thời điểm mới nhất)
        
        Returns:
            list: Danh sách dữ liệu theo thời gian
        """
        if self.df is None:
            return []
        
        try:
            # Lọc theo trạm
            if location_id and location_id != 'all':
                location_id_int = int(location_id)
                station_data = self.df[self.df['location_id'] == location_id_int]
            else:
                station_data = self.df.copy()
            
            if station_data.empty:
                return []
            
            # Lọc theo thời gian
            latest_time = station_data['timestamp'].max()
            start_time = latest_time - timedelta(hours=hours)
            history = station_data[station_data['timestamp'] >= start_time].copy()
            
            # Tính trung bình nếu lấy tất cả trạm
            if location_id == 'all' or not location_id:
                history = history.groupby('timestamp').mean(numeric_only=True).reset_index()
            
            history = history.sort_values('timestamp')
            
            # Format kết quả
            result = []
            for _, row in history.iterrows():
                pollutants = self._extract_pollutants(row)
                aqi = AQICalculator.calculate_aqi(pollutants)
                
                formatted = Formatter.format_historical_data(row)
                formatted['aqi'] = aqi
                result.append(formatted)
            
            return result
            
        except Exception as e:
            logger.error(f"Lỗi trong get_historical_data: {e}")
            return []
    
    def get_latest_timestamp(self, location_id=None):
        """
        Lấy timestamp mới nhất từ dữ liệu.
        
        Args:
            location_id: ID của trạm (optional)
        
        Returns:
            datetime: Timestamp mới nhất
        """
        if self.df is None:
            logger.warning("Chưa có dữ liệu, sử dụng thời gian hiện tại")
            return datetime.now()
        
        try:
            if location_id and location_id != 'all':
                location_id_int = int(location_id)
                station_data = self.df[self.df['location_id'] == location_id_int]
                
                if not station_data.empty:
                    latest = station_data['timestamp'].max()
                else:
                    latest = self.df['timestamp'].max()
            else:
                latest = self.df['timestamp'].max()
            
            # Xử lý giá trị NaT
            if pd.isna(latest):
                logger.warning("Timestamp là NaT, sử dụng thời gian hiện tại")
                return datetime.now()
            
            # Chuyển đổi nếu cần
            if isinstance(latest, str):
                latest = datetime.fromisoformat(latest)
            
            return latest
            
        except Exception as e:
            logger.error(f"Lỗi khi lấy timestamp: {e}")
            return datetime.now()
    
    ## Summary Methods ##
    
    def get_data_summary(self):
        """
        Lấy thống kê tổng quan về dữ liệu.
        
        Returns:
            dict: Thống kê bao gồm số bản ghi, khoảng thời gian, AQI trung bình...
        """
        if self.df is None:
            return {}
        
        try:
            # Tính AQI trung bình
            avg_pollutants = {
                col: self.df[col].mean()
                for col in self.POLLUTANT_COLUMNS
            }
            avg_aqi = AQICalculator.calculate_aqi(avg_pollutants)
            
            return {
                'total_records': len(self.df),
                'stations_count': self.df['location_id'].nunique(),
                'date_range': {
                    'start': Formatter.format_timestamp(self.df['timestamp'].min()),
                    'end': Formatter.format_timestamp(self.df['timestamp'].max())
                },
                'avg_aqi': avg_aqi,
                'avg_pm25': Formatter.format_pollutant_value(self.df['pm25'].mean()),
                'max_pm25': Formatter.format_pollutant_value(self.df['pm25'].max()),
                'min_pm25': Formatter.format_pollutant_value(self.df['pm25'].min())
            }
            
        except Exception as e:
            logger.error(f"Lỗi trong get_data_summary: {e}")
            return {}
    
    ## Helper Methods ##
    
    def _extract_pollutants(self, row):
        """Trích xuất giá trị các chất ô nhiễm từ một dòng dữ liệu"""
        return {
            col: row[col] if pd.notna(row[col]) else 0
            for col in self.POLLUTANT_COLUMNS
        }
    
    def _format_current_data(self, row):
        """
        Format dữ liệu hiện tại để trả về API.
        
        Args:
            row: Dòng dữ liệu từ DataFrame
        
        Returns:
            dict: Dữ liệu đã được format với AQI và thông tin mức độ
        """
        pollutants = self._extract_pollutants(row)
        
        aqi = AQICalculator.calculate_aqi(pollutants)
        level_info = AQICalculator.get_aqi_level(aqi)
        health_desc = AQICalculator.get_health_description(aqi)
        
        return Formatter.format_current_data(row, aqi, level_info, health_desc)