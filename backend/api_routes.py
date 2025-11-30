"""API Routes - Xử lý các endpoint"""

from flask import Blueprint, jsonify, request
from config import Config
from datetime import datetime
import traceback

# Khởi tạo Blueprint
api = Blueprint('api', __name__, url_prefix='/api')

# Global handlers
data_handler = None
forecast_model = None


def init_api(dh, fm):
    """Khởi tạo API với data handler và forecast model"""
    global data_handler, forecast_model
    data_handler = dh
    forecast_model = fm

## Helper Functions ##

def error_response(message, status_code=500, error_code=None):
    """Tạo response lỗi chuẩn hóa"""
    return jsonify({
        'status': 'error',
        'message': message,
        'timestamp': datetime.now().isoformat(),
        'error_code': error_code or f'ERR_{status_code}'
    }), status_code


def success_response(data, message=None):
    """Tạo response thành công chuẩn hóa"""
    response = {
        'status': 'success',
        'data': data,
        'timestamp': datetime.now().isoformat()
    }
    if message:
        response['message'] = message
    return jsonify(response), 200


def parse_location_id(location_id_str):
    """
    Chuyển đổi location_id từ string sang int
    Trả về 'all' nếu input là 'all', None nếu invalid
    """
    if location_id_str == 'all':
        return 'all'
    try:
        return int(location_id_str)
    except ValueError:
        return None


def check_data_handler():
    """Kiểm tra data handler đã được khởi tạo chưa"""
    if data_handler is None or data_handler.df is None:
        return False
    return True

## API Endpoints ##

@api.route('/stations', methods=['GET'])
def get_stations():
    """Lấy danh sách các trạm quan trắc"""
    try:
        if data_handler is None:
            return error_response('Data handler chưa được khởi tạo', 503, 'DATA_HANDLER_NOT_INIT')
        
        stations = data_handler.get_stations()
        if not stations:
            return error_response('Không tìm thấy trạm nào', 404, 'NO_STATIONS')
        
        return jsonify(stations), 200
    
    except Exception as e:
        print(f"[ERROR] /stations: {e}")
        traceback.print_exc()
        return error_response(f'Lỗi khi lấy danh sách trạm: {str(e)}')


@api.route('/current', methods=['GET'])
def get_current():
    """Lấy dữ liệu chất lượng không khí hiện tại"""
    try:
        if not check_data_handler():
            return error_response('Dữ liệu chưa được tải', 503, 'DATA_NOT_LOADED')
        
        # Parse location_id
        location_id = parse_location_id(request.args.get('location_id', 'all'))
        if location_id is None:
            return error_response('location_id không hợp lệ', 400, 'INVALID_LOCATION_ID')
        
        # Lấy dữ liệu
        current_data = data_handler.get_latest_data(location_id)
        if not current_data:
            return error_response(f'Không có dữ liệu cho vị trí {location_id}', 404, 'NO_DATA')
        
        return jsonify(current_data), 200
    
    except Exception as e:
        print(f"[ERROR] /current: {e}")
        traceback.print_exc()
        return error_response(f'Lỗi khi lấy dữ liệu hiện tại: {str(e)}')


@api.route('/history', methods=['GET'])
def get_history():
    """Lấy dữ liệu lịch sử theo khoảng thời gian"""
    try:
        if not check_data_handler():
            return error_response('Dữ liệu chưa được tải', 503, 'DATA_NOT_LOADED')
        
        # Parse parameters
        location_id = parse_location_id(request.args.get('location_id', 'all'))
        hours = request.args.get('hours', 24, type=int)
        
        # Validate
        if location_id is None:
            return error_response('location_id không hợp lệ', 400, 'INVALID_LOCATION_ID')
        
        if not (1 <= hours <= 168):  # Tối đa 7 ngày
            return error_response('Số giờ phải từ 1 đến 168', 400, 'INVALID_HOURS')
        
        # Lấy dữ liệu
        historical_data = data_handler.get_historical_data(location_id, hours)
        if not historical_data:
            return error_response('Không có dữ liệu lịch sử', 404, 'NO_DATA')
        
        return jsonify(historical_data), 200
    
    except Exception as e:
        print(f"[ERROR] /history: {e}")
        traceback.print_exc()
        return error_response(f'Lỗi khi lấy dữ liệu lịch sử: {str(e)}')


@api.route('/forecast', methods=['GET'])
def get_forecast():
    """Dự báo chất lượng không khí"""
    try:
        if forecast_model is None:
            return error_response('Model dự báo chưa được khởi tạo', 503, 'MODEL_NOT_INIT')
        
        # Parse parameters
        location_id = parse_location_id(request.args.get('location_id', 'all'))
        hours = request.args.get('hours', 8, type=int)
        
        # Validate
        if location_id is None:
            return error_response('location_id không hợp lệ', 400, 'INVALID_LOCATION_ID')
        
        if not (1 <= hours <= 24):
            return error_response('Số giờ dự báo phải từ 1 đến 24', 400, 'INVALID_HOURS')
        
        # Thực hiện dự báo
        forecast_data = forecast_model.predict(location_id, hours)
        if not forecast_data:
            return error_response('Không thể tạo dự báo', 500, 'FORECAST_FAILED')
        
        summary = forecast_model.get_forecast_summary(forecast_data)
        
        return jsonify({
            'predictions': forecast_data,
            'summary': summary
        }), 200
    
    except Exception as e:
        print(f"[ERROR] /forecast: {e}")
        traceback.print_exc()
        return error_response(f'Lỗi khi tạo dự báo: {str(e)}')


@api.route('/alert', methods=['GET'])
def get_alert():
    """Kiểm tra và lấy thông tin cảnh báo"""
    try:
        if data_handler is None:
            return error_response('Data handler chưa được khởi tạo', 503, 'DATA_NOT_LOADED')
        
        # Parse location_id
        location_id = parse_location_id(request.args.get('location_id', 'all'))
        if location_id is None:
            return error_response('location_id không hợp lệ', 400, 'INVALID_LOCATION_ID')
        
        # Lấy dữ liệu hiện tại
        current_data = data_handler.get_latest_data(location_id)
        if not current_data:
            return error_response(f'Không có dữ liệu cho vị trí {location_id}', 404, 'NO_DATA')
        
        # Kiểm tra ngưỡng cảnh báo
        aqi = current_data['aqi']
        has_alert = aqi > Config.ALERT_THRESHOLD
        
        alert_response = {
            'has_alert': has_alert,
            'aqi': aqi,
            'level': current_data['level'],
            'color': current_data['color'],
            'message': self._get_alert_message(has_alert, current_data)
        }
        
        # Thêm thông báo phù hợp
        if has_alert:
            alert_response['message'] = f"⚠️ CẢNH BÁO: Chất lượng không khí {current_data['level']} - AQI: {aqi}"
        else:
            alert_response['message'] = "Chất lượng không khí trong giới hạn an toàn"
        
        return jsonify(alert_response), 200
    
    except Exception as e:
        print(f"[ERROR] /alert: {e}")
        traceback.print_exc()
        return error_response(f'Lỗi khi kiểm tra cảnh báo: {str(e)}')


@api.route('/summary', methods=['GET'])
def get_summary():
    """Lấy thống kê tổng quan về dữ liệu"""
    try:
        if data_handler is None:
            return error_response('Data handler chưa được khởi tạo', 503, 'DATA_NOT_LOADED')
        
        summary = data_handler.get_data_summary()
        return jsonify(summary), 200
    
    except Exception as e:
        print(f"[ERROR] /summary: {e}")
        traceback.print_exc()
        return error_response(f'Lỗi khi lấy thống kê: {str(e)}')


@api.route('/health', methods=['GET'])
def health_check():
    """Kiểm tra trạng thái hoạt động của hệ thống"""
    try:
        data_loaded = check_data_handler()
        
        status = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'components': {
                'data_handler': data_loaded,
                'forecast_model': forecast_model is not None,
                'total_records': len(data_handler.df) if data_loaded else 0
            }
        }
        return jsonify(status), 200
    
    except Exception as e:
        print(f"[ERROR] /health: {e}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

## Error Handlers ##

@api.errorhandler(404)
def not_found(error):
    return error_response('Không tìm thấy tài nguyên', 404, 'NOT_FOUND')


@api.errorhandler(500)
def internal_error(error):
    return error_response('Lỗi server nội bộ', 500, 'INTERNAL_ERROR')