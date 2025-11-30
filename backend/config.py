"""
Configuration Module - Cấu hình hệ thống

Module này chứa tất cả các thiết lập cấu hình cho ứng dụng
Air Quality Monitoring System, bao gồm:
- Cấu hình Flask
- Đường dẫn dữ liệu
- Ngưỡng AQI và cảnh báo
- Cấu hình Model API
- Thông tin các trạm quan trắc
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load biến môi trường từ file .env
load_dotenv()

# Thư mục gốc của project
BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    """
    Lớp cấu hình cơ sở - chứa tất cả các thiết lập mặc định.
    
    Các lớp con (DevelopmentConfig, ProductionConfig, TestingConfig)
    sẽ kế thừa và ghi đè các giá trị cần thiết.
    """
    
    ## Flask Core Settings ##
    
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    CORS_ORIGINS = ['*']
    
    ## Data Paths - Đường dẫn file dữ liệu ##
    
    CSV_FILE_PATH = os.getenv(
        'CSV_FILE_PATH',
        os.path.join(BASE_DIR, 'data', 'hanoi_realtime_data_updated.csv')
    )
    
    STATIONS_JSON_PATH = os.getenv(
        'STATIONS_JSON_PATH',
        os.path.join(BASE_DIR, 'data', 'stations.json')
    )
    
    ## API & Cache Settings ##
    
    API_PREFIX = '/api'
    CACHE_TYPE = 'simple'
    CACHE_DEFAULT_TIMEOUT = 300  # 5 phút
    
    ## AQI Thresholds - Ngưỡng phân loại chất lượng không khí ##
    ## Theo tiêu chuẩn VN-AQI ##
    
    AQI_THRESHOLDS = {
        'good': {
            'min': 0, 'max': 50,
            'label': 'Tốt',
            'color': '#00e400'
        },
        'moderate': {
            'min': 51, 'max': 100,
            'label': 'Trung bình',
            'color': '#ffff00'
        },
        'unhealthy_sensitive': {
            'min': 101, 'max': 150,
            'label': 'Kém',
            'color': '#ff7e00'
        },
        'unhealthy': {
            'min': 151, 'max': 200,
            'label': 'Xấu',
            'color': '#ff0000'
        },
        'very_unhealthy': {
            'min': 201, 'max': 300,
            'label': 'Rất xấu',
            'color': '#8f3f97'
        },
        'hazardous': {
            'min': 301, 'max': 500,
            'label': 'Nguy hại',
            'color': '#7e0023'
        }
    }
    
    ## Alert & Forecast Settings ##
    
    ALERT_THRESHOLD = 150      # Ngưỡng cảnh báo AQI
    FORECAST_HOURS = 8         # Số giờ dự báo mặc định
    HISTORY_HOURS = 24         # Số giờ lịch sử mặc định
    
    ## Model API Configuration ##
    
    MODEL_API_URL = os.getenv('MODEL_API_URL', 'http://localhost:8000')
    MODEL_API_TIMEOUT = int(os.getenv('MODEL_API_TIMEOUT', '60'))
    
    # Bật/tắt sử dụng model thực
    USE_REAL_MODEL = os.getenv('USE_REAL_MODEL', 'true').lower() == 'true'
    
    # Fallback sang mock data khi Model API lỗi
    FALLBACK_TO_MOCK = os.getenv('FALLBACK_TO_MOCK', 'false').lower() == 'true'
    
    # =========================================================================
    # Station Names - Danh sách trạm quan trắc Hà Nội
    # =========================================================================
    
    STATION_NAMES = {
        # Trạm quốc tế
        2539: "US Diplomatic Post: Hanoi",
        7441: "Hanoi",
        1285357: "SPARTAN - Vietnam Acad. Sci.",
        
        # Các trạm nội thành
        2161290: "An Khánh",
        2161291: "Cầu Diễn",
        2161292: "Số 46, phố Lưu Quang Vũ",
        2161293: "Chúc Sơn",
        2161294: "Cung thiếu nhi",
        2161295: "Đầm Trấu",
        2161296: "Đảo Dự Tử",
        2161298: "Đông Kinh Nghĩa Thục",
        2161299: "Hàng Bầu",
        2161300: "Hoàn Kiếm",
        2161301: "Khương Trung",
        2161303: "Kim Liên",
        2161304: "Lê Trực",
        2161306: "Minh Khai - Bắc Từ Liêm",
        2161307: "Mỹ Đình",
        2161308: "Phạm Văn Đồng",
        2161309: "Pháp Vân",
        2161313: "Tân Mai",
        2161314: "Tây Hồ Tây",
        2161315: "Tây Mỗ",
        2161316: "Thành Công",
        2161318: "Từ Liêm",
        2161320: "Vân Hà",
        2161321: "Vân Quán",
        2161322: "Vòng La",
        
        # Trạm bổ sung
        4946811: "556 Nguyễn Văn Cừ",
        4946812: "Công viên hồ điều hòa Nhân Chính, Khuất Duy Tiến",
        4946813: "ĐH Bách Khoa - cổng Parabol đường Giải Phóng"
    }
    
    ## Helper Methods ##
    
    @classmethod
    def print_config(cls):
        """In ra cấu hình hiện tại để debug"""
        
        env = os.getenv('FLASK_ENV', 'development')
        
        print("\n" + "=" * 70)
        print(" " * 25 + "CONFIGURATION")
        print("=" * 70)
        
        print(f"\n📌 Environment: {env}")
        print(f"📌 Debug Mode: {cls.DEBUG}")
        
        print("\n" + "-" * 70)
        print("🤖 Model API:")
        print(f"   • URL: {cls.MODEL_API_URL}")
        print(f"   • Timeout: {cls.MODEL_API_TIMEOUT}s")
        print(f"   • Use Real Model: {cls.USE_REAL_MODEL}")
        print(f"   • Fallback to Mock: {cls.FALLBACK_TO_MOCK}")
        
        print("\n" + "-" * 70)
        print("📊 Forecast Settings:")
        print(f"   • Forecast Hours: {cls.FORECAST_HOURS}")
        print(f"   • History Hours: {cls.HISTORY_HOURS}")
        print(f"   • Alert Threshold: {cls.ALERT_THRESHOLD}")
        
        print("\n" + "-" * 70)
        print("📁 Data Files:")
        print(f"   • CSV: {cls.CSV_FILE_PATH}")
        print(f"   • Stations: {cls.STATIONS_JSON_PATH}")
        
        print("\n" + "=" * 70 + "\n")

## Environment-specific Configurations ##

class DevelopmentConfig(Config):
    """Cấu hình cho môi trường phát triển"""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Cấu hình cho môi trường production"""
    DEBUG = False
    TESTING = False
    
    # Production sử dụng Model API riêng
    MODEL_API_URL = os.getenv('MODEL_API_URL', 'http://production-model-api:8000')


class TestingConfig(Config):
    """Cấu hình cho môi trường testing"""
    DEBUG = True
    TESTING = True
    
    # Testing không dùng real model
    USE_REAL_MODEL = False
    FALLBACK_TO_MOCK = True

## Config Registry ##

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config(env=None):
    """
    Lấy class cấu hình theo tên môi trường.
    
    Args:
        env: Tên môi trường ('development', 'production', 'testing')
             Nếu None, sẽ đọc từ biến môi trường FLASK_ENV
    
    Returns:
        Config class tương ứng
    """
    if env is None:
        env = os.getenv('FLASK_ENV', 'development')
    
    return config.get(env, config['default'])