"""
Air Quality Monitoring System - Hanoi
Main Application Entry Point

Hệ thống giám sát và dự báo chất lượng không khí Hà Nội
"""

from flask import Flask, render_template, jsonify
from flask_cors import CORS
from datetime import datetime
from dotenv import load_dotenv
import os
import sys

# Load biến môi trường
load_dotenv()

from config import config
from data_handler import DataHandler
from forecast_model import ForecastModel
from api_routes import api, init_api

## Application Factory ##

def create_app(config_name=None):
    """
    Factory pattern để tạo Flask application
    
    Args:
        config_name: Tên cấu hình ('development', 'production', 'testing')
    
    Returns:
        Flask app instance đã được cấu hình
    """
    
    # Xác định môi trường
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')
    
    # Khởi tạo Flask app
    app = Flask(
        __name__,
        static_folder='../frontend/static',
        template_folder='../frontend/templates'
    )
    app.config.from_object(config[config_name])
    
    # Cấu hình CORS cho API
    CORS(app, resources={
        r"/api/*": {
            "origins": "*",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "Cache-Control"],
            "expose_headers": ["Content-Type"],
            "supports_credentials": False
        }
    })
    
    # Kiểm tra có phải reloader process không (tránh in log 2 lần)
    is_main_process = os.environ.get('WERKZEUG_RUN_MAIN') != 'true'
    
    if is_main_process:
        print_startup_banner()
    
    # Load dữ liệu
    data_handler, forecast_model = initialize_components(app, is_main_process)
    
    # Đăng ký API routes
    init_api(data_handler, forecast_model)
    app.register_blueprint(api)
    
    # Đăng ký các route và error handler
    register_routes(app, data_handler, config_name)
    register_error_handlers(app)
    
    if is_main_process:
        print("=" * 60 + "\n")
    
    return app


def print_startup_banner():
    """In banner khởi động ứng dụng"""
    print("\n" + "=" * 60)
    print("🚀 AIR QUALITY MONITORING - HANOI")
    print("=" * 60)


def initialize_components(app, show_log=True):
    """
    Khởi tạo các thành phần chính: DataHandler và ForecastModel
    
    Returns:
        tuple: (data_handler, forecast_model)
    """
    csv_path = app.config['CSV_FILE_PATH']
    stations_json_path = app.config['STATIONS_JSON_PATH']
    
    # Kiểm tra file dữ liệu
    if not os.path.exists(csv_path):
        print(f"[ERROR] Không tìm thấy file CSV: {csv_path}")
        sys.exit(1)
    
    # Khởi tạo DataHandler
    data_handler = DataHandler(csv_path, stations_json_path)
    
    if data_handler.df is None or len(data_handler.df) == 0:
        print("[ERROR] Không thể tải dữ liệu")
        sys.exit(1)
    
    if show_log:
        record_count = len(data_handler.df)
        station_count = data_handler.df['location_id'].nunique()
        print(f"✅ Đã tải {record_count:,} bản ghi từ {station_count} trạm quan trắc")
    
    # Khởi tạo ForecastModel
    forecast_model = None
    try:
        forecast_model = ForecastModel(data_handler)
    except Exception as e:
        print(f"[WARNING] Không thể khởi tạo model dự báo: {e}")
    
    return data_handler, forecast_model

## Route Registration ##

def register_routes(app, data_handler, config_name):
    """Đăng ký các route chính của ứng dụng"""
    
    @app.route('/')
    def index():
        """Trang chủ - Dashboard"""
        try:
            return render_template('index.html')
        except Exception as e:
            return render_error_page(str(e)), 500
    
    @app.route('/info')
    def app_info():
        """Thông tin về ứng dụng và các API endpoints"""
        
        # Thống kê dữ liệu
        data_status = {'loaded': False, 'records': 0, 'stations': 0}
        if data_handler.df is not None:
            data_status = {
                'loaded': True,
                'records': len(data_handler.df),
                'stations': data_handler.df['location_id'].nunique()
            }
        
        info = {
            'app_name': 'Air Quality Monitoring System - Hanoi',
            'version': '2.0.0',
            'description': 'Ứng dụng dự báo và cảnh báo chất lượng không khí Hà Nội',
            'environment': config_name,
            'data_status': data_status,
            'api_endpoints': {
                'stations': '/api/stations',
                'current': '/api/current?location_id=<id>',
                'history': '/api/history?location_id=<id>&hours=<hours>',
                'forecast': '/api/forecast?location_id=<id>&hours=<hours>',
                'alert': '/api/alert?location_id=<id>',
                'summary': '/api/summary',
                'health': '/api/health'
            }
        }
        return jsonify(info), 200


def register_error_handlers(app):
    """Đăng ký các error handler"""
    
    @app.errorhandler(404)
    def page_not_found(e):
        return jsonify({
            'status': 'error',
            'message': 'Không tìm thấy trang',
            'error_code': 'NOT_FOUND',
            'timestamp': datetime.now().isoformat()
        }), 404
    
    @app.errorhandler(500)
    def internal_server_error(e):
        return jsonify({
            'status': 'error',
            'message': 'Lỗi server nội bộ',
            'error_code': 'INTERNAL_ERROR',
            'timestamp': datetime.now().isoformat()
        }), 500


def render_error_page(error_message):
    """Render trang lỗi khi không load được template"""
    return f"""
    <!DOCTYPE html>
    <html lang="vi">
    <head>
        <meta charset="UTF-8">
        <title>Lỗi hệ thống</title>
        <style>
            body {{
                font-family: 'Segoe UI', Arial, sans-serif;
                max-width: 800px;
                margin: 50px auto;
                padding: 20px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
            }}
            .error-box {{
                background: white;
                color: #333;
                padding: 40px;
                border-radius: 12px;
                box-shadow: 0 10px 40px rgba(0,0,0,0.3);
            }}
            h1 {{ color: #e74c3c; margin-bottom: 20px; }}
            p {{ line-height: 1.6; }}
            .error-detail {{ 
                background: #f8f9fa; 
                padding: 15px; 
                border-radius: 6px;
                font-family: monospace;
                margin-top: 20px;
            }}
        </style>
    </head>
    <body>
        <div class="error-box">
            <h1>⚠️ Lỗi Template</h1>
            <p>Không thể tải giao diện dashboard.</p>
            <div class="error-detail">
                <strong>Chi tiết:</strong> {error_message}
            </div>
        </div>
    </body>
    </html>
    """


## Main Entry Point ##

def main():
    """Hàm chính để chạy ứng dụng"""
    
    app = create_app()
    
    # Lấy cấu hình từ biến môi trường
    host = os.getenv('FLASK_HOST', '0.0.0.0')
    port = int(os.getenv('FLASK_PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    
    # In thông tin server (chỉ ở main process)
    is_main_process = os.environ.get('WERKZEUG_RUN_MAIN') != 'true'
    
    if is_main_process:
        print(f"🌍 Server: http://127.0.0.1:{port}")
        print(f"📡 API: http://127.0.0.1:{port}/api")
        print(f"🔧 Debug: {'ON' if debug else 'OFF'}")
        print("=" * 60)
        print("✨ Nhấn Ctrl+C để dừng server\n")
    
    # Chạy server
    try:
        app.run(
            host=host,
            port=port,
            debug=debug,
            threaded=True,
            use_reloader=debug
        )
    except KeyboardInterrupt:
        print("\n" + "=" * 60)
        print("👋 Đang tắt server...")
        print("=" * 60)
        sys.exit(0)


if __name__ == '__main__':
    main()