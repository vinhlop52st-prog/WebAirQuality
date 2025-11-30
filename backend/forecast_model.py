"""
Forecast Model Module - Dự báo chất lượng không khí

Module này thực hiện dự báo AQI bằng cách:
- Kết nối với Model API (LSTM/ML model)
- Format kết quả về chuẩn của ứng dụng
- Tạo báo cáo tổng hợp dự báo
"""

import numpy as np
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional

from config import Config
from aqi_calculator import AQICalculator
from utils import Formatter
from model_api_client import ModelAPIClient

logger = logging.getLogger(__name__)


class ForecastModel:
    """
    Lớp thực hiện dự báo chất lượng không khí.
    
    Kết nối với Model API bên ngoài để lấy predictions từ model ML/DL,
    sau đó format và tính toán các chỉ số cần thiết.
    
    Attributes:
        data_handler: DataHandler instance để lấy dữ liệu lịch sử
        model_client: Client kết nối với Model API
    """
    
    # Mapping các tên field có thể có trong API response
    POLLUTANT_ALIASES = {
        'pm25': ['pm25', 'PM2.5', 'PM25', 'pm2_5', 'pm2_5_cams'],
        'pm10': ['pm10', 'PM10', 'pm10_cams'],
        'o3': ['o3', 'O3', 'ozone', 'ozone_cams'],
        'no2': ['no2', 'NO2', 'nitrogen_dioxide', 'nitrogen_dioxide_cams'],
        'so2': ['so2', 'SO2', 'sulphur_dioxide', 'sulphur_dioxide_cams'],
        'co': ['co', 'CO', 'carbon_monoxide', 'carbon_monoxide_cams']
    }
    
    def __init__(self, data_handler):
        """
        Khởi tạo ForecastModel.
        
        Args:
            data_handler: DataHandler instance để lấy timestamp và dữ liệu
        """
        self.data_handler = data_handler
        
        # Khởi tạo Model API Client
        self.model_client = ModelAPIClient(
            api_url=Config.MODEL_API_URL,
            timeout=Config.MODEL_API_TIMEOUT
        )
        
        # Kiểm tra kết nối với Model API
        self._check_api_connection()
    
    def _check_api_connection(self):
        """Kiểm tra và log trạng thái kết nối với Model API"""
        logger.info("=" * 60)
        logger.info("ForecastModel - Initializing with Real Model API")
        logger.info("=" * 60)
        
        if self.model_client.health_check():
            logger.info("[OK] Model API is ready")
        else:
            logger.warning("[WARNING] Model API is not available")
            logger.warning("         Predictions may fail until API is online")
    
    ## Main Prediction Method ##
    
    def predict(self, location_id: Optional[int] = None, hours: int = 8) -> List[Dict]:
        """
        Thực hiện dự báo chất lượng không khí.
        
        Args:
            location_id: ID của trạm quan trắc (None = tất cả)
            hours: Số giờ cần dự báo (mặc định: 8)
        
        Returns:
            List các prediction đã được format
        """
        try:
            logger.info(f"[FORECAST] Location: {location_id}, Hours: {hours}")
            
            # Chuyển đổi location_id sang string (API yêu cầu)
            location_id_str = str(location_id) if location_id is not None else None
            
            # Gọi Model API
            result = self.model_client.predict(
                location_id=location_id_str,
                forecast_hours=hours
            )
            
            # Kiểm tra kết quả
            if not result['success']:
                logger.error(f"[ERROR] Model API failed: {result['message']}")
                return []
            
            # Trích xuất predictions cho location cần thiết
            raw_predictions = self._extract_predictions(
                result['predictions'],
                location_id_str
            )
            
            if not raw_predictions:
                logger.warning("[WARNING] No predictions in API response")
                return []
            
            # Format predictions về chuẩn của app
            formatted = self._format_predictions(raw_predictions, hours, location_id)
            logger.info(f"[OK] Generated {len(formatted)} predictions")
            
            return formatted
            
        except Exception as e:
            logger.error(f"[ERROR] Forecast failed: {e}", exc_info=True)
            return []
    
    def _extract_predictions(self, predictions_dict: Dict, location_id_str: Optional[str]) -> List:
        """
        Trích xuất predictions từ response của API.
        
        Args:
            predictions_dict: Dict predictions từ API
            location_id_str: Location ID cần lấy
        
        Returns:
            List predictions cho location được yêu cầu
        """
        if not predictions_dict:
            return []
        
        # Ưu tiên location được yêu cầu
        if location_id_str and location_id_str in predictions_dict:
            return predictions_dict[location_id_str]
        
        # Fallback: lấy location đầu tiên
        first_location = list(predictions_dict.keys())[0]
        logger.debug(f"Using predictions from location: {first_location}")
        return predictions_dict[first_location]
    
    ## Prediction Formatting ##
    
    def _format_predictions(
        self,
        raw_predictions,
        hours: int,
        location_id: Optional[int] = None
    ) -> List[Dict]:
        """
        Format predictions từ Model API về format chuẩn của app.
        
        Args:
            raw_predictions: Predictions thô từ API (list hoặc dict)
            hours: Số giờ cần lấy
            location_id: ID location để lấy base time
        
        Returns:
            List predictions đã format
        """
        if raw_predictions is None:
            logger.error("raw_predictions is None")
            return []
        
        # Chuyển đổi về list nếu cần
        predictions_list = self._normalize_predictions(raw_predictions)
        
        if not predictions_list:
            return []
        
        # Giới hạn số lượng
        predictions_list = predictions_list[:hours]
        
        # Lấy thời gian cơ sở từ dữ liệu CSV
        base_time = self._get_base_time(location_id)
        
        # Format từng prediction
        formatted = []
        for i, pred in enumerate(predictions_list):
            formatted_point = self._format_single_prediction(pred, i, base_time)
            if formatted_point:
                formatted.append(formatted_point)
        
        logger.debug(f"Formatted {len(formatted)}/{len(predictions_list)} predictions")
        return formatted
    
    def _normalize_predictions(self, raw_predictions) -> List:
        """
        Chuẩn hóa predictions về dạng list.
        
        Xử lý các format khác nhau từ API:
        - List trực tiếp
        - Dict với keys T+1, T+2, ...
        - Dict với key 'predictions', 'data', 'forecast'
        """
        # Đã là list
        if isinstance(raw_predictions, list):
            return raw_predictions
        
        # Xử lý dict
        if isinstance(raw_predictions, dict):
            # Format T+N (T+1, T+2, ...)
            if any(key.startswith('T+') for key in raw_predictions.keys()):
                sorted_keys = sorted(
                    raw_predictions.keys(),
                    key=lambda x: int(x.replace('T+', ''))
                )
                return [raw_predictions[key] for key in sorted_keys]
            
            # Các key thường gặp
            for key in ['predictions', 'data', 'forecast']:
                if key in raw_predictions:
                    return raw_predictions[key]
            
            # Fallback: convert values thành list
            return list(raw_predictions.values())
        
        logger.error(f"Unexpected predictions type: {type(raw_predictions)}")
        return []
    
    def _get_base_time(self, location_id: Optional[int]) -> datetime:
        """Lấy thời gian cơ sở từ dữ liệu CSV"""
        try:
            base_time = self.data_handler.get_latest_timestamp(location_id)
            logger.debug(f"Base time from CSV: {base_time}")
            return base_time
        except Exception as e:
            logger.warning(f"Cannot get CSV timestamp, using current time: {e}")
            return datetime.now()
    
    def _format_single_prediction(
        self,
        pred: Dict,
        index: int,
        base_time: datetime
    ) -> Optional[Dict]:
        """
        Format một prediction đơn lẻ.
        
        Args:
            pred: Dict chứa prediction data
            index: Thứ tự của prediction (0, 1, 2, ...)
            base_time: Thời gian cơ sở
        
        Returns:
            Dict prediction đã format hoặc None nếu lỗi
        """
        if not isinstance(pred, dict):
            logger.warning(f"Prediction {index} is not dict, skipping")
            return None
        
        try:
            # Parse timestamp
            timestamp = self._parse_timestamp(pred, index, base_time)
            
            # Extract giá trị các chất ô nhiễm
            pollutant_values = self._extract_pollutant_values(pred)
            
            # Tính hoặc lấy AQI
            aqi = self._get_aqi(pred, pollutant_values)
            
            # Format theo chuẩn app
            return Formatter.format_forecast_data(timestamp, aqi, pollutant_values)
            
        except Exception as e:
            logger.error(f"Error formatting prediction {index}: {e}")
            return None
    
    def _parse_timestamp(self, pred: Dict, index: int, base_time: datetime) -> datetime:
        """Parse timestamp từ prediction hoặc tính từ base_time"""
        timestamp = pred.get('timestamp')
        
        if timestamp is None:
            # Tính từ base_time + offset
            return base_time + timedelta(hours=index + 1)
        
        if isinstance(timestamp, str):
            try:
                return datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            except ValueError:
                return base_time + timedelta(hours=index + 1)
        
        return timestamp
    
    def _extract_pollutant_values(self, pred: Dict) -> Dict[str, float]:
        """
        Trích xuất giá trị các chất ô nhiễm từ prediction.
        
        Hỗ trợ nhiều format tên field khác nhau từ API.
        """
        values = {}
        
        for pollutant, aliases in self.POLLUTANT_ALIASES.items():
            value = 0
            for alias in aliases:
                if alias in pred and pred[alias] is not None:
                    value = float(pred[alias])
                    break
            values[pollutant] = value
        
        return values
    
    def _get_aqi(self, pred: Dict, pollutant_values: Dict[str, float]) -> int:
        """Lấy AQI từ prediction hoặc tự tính"""
        aqi = pred.get('aqi') or pred.get('AQI')
        
        if aqi is not None:
            return int(float(aqi))
        
        return AQICalculator.calculate_aqi(pollutant_values)
    

    ## Summary Generation ##
    
    def get_forecast_summary(self, forecast_data: List[Dict]) -> Dict:
        """
        Tạo báo cáo tổng hợp từ dữ liệu dự báo.
        
        Args:
            forecast_data: List predictions đã format
        
        Returns:
            Dict chứa các thống kê tổng hợp:
            - avg_aqi, max_aqi, min_aqi: Thống kê AQI
            - avg_pm25: PM2.5 trung bình
            - trend: Xu hướng (increasing/decreasing)
            - alert_hours: Số giờ vượt ngưỡng cảnh báo
        """
        if not forecast_data:
            return {}
        
        try:
            aqi_values = [f['aqi'] for f in forecast_data]
            pm25_values = [f['pm25'] for f in forecast_data]
            
            # Xác định xu hướng
            trend = 'increasing' if aqi_values[-1] > aqi_values[0] else 'decreasing'
            
            # Đếm số giờ vượt ngưỡng
            alert_hours = sum(1 for aqi in aqi_values if aqi > Config.ALERT_THRESHOLD)
            
            return {
                'avg_aqi': round(np.mean(aqi_values), 1),
                'max_aqi': int(max(aqi_values)),
                'min_aqi': int(min(aqi_values)),
                'avg_pm25': round(np.mean(pm25_values), 1),
                'trend': trend,
                'alert_hours': alert_hours,
                'total_hours': len(forecast_data)
            }
            
        except Exception as e:
            logger.error(f"Error creating summary: {e}")
            return {}