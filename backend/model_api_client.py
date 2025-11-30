"""
Model API Client - Kết nối với Model API để lấy dự báo

Module này cung cấp client để giao tiếp với Model API bên ngoài,
bao gồm:
- Gọi API prediction với retry mechanism
- Health check kiểm tra trạng thái API
- Xử lý các lỗi kết nối
"""

import time
import logging
import requests
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class ModelAPIClient:
    """
    Client để gọi Model API và lấy predictions.
    
    Hỗ trợ:
        - Automatic retry khi request failed
        - Timeout handling
        - Health check
    
    Attributes:
        api_url: URL của Model API
        timeout: Thời gian timeout cho mỗi request (seconds)
        max_retries: Số lần retry tối đa
        retry_delay: Thời gian chờ giữa các lần retry (seconds)
    """
    
    def __init__(
        self,
        api_url: str = "http://localhost:8000",
        timeout: int = 60,
        max_retries: int = 3,
        retry_delay: int = 2
    ):
        """
        Khởi tạo Model API Client.
        
        Args:
            api_url: URL của Model API
            timeout: Timeout cho mỗi request (seconds)
            max_retries: Số lần retry nếu failed
            retry_delay: Delay giữa các lần retry (seconds)
        """
        self.api_url = api_url.rstrip('/')
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        logger.info(f"[ModelAPIClient] Initialized")
        logger.info(f"  - URL: {self.api_url}")
        logger.info(f"  - Timeout: {self.timeout}s")
        logger.info(f"  - Max Retries: {self.max_retries}")
    
    ## Main Prediction Method ##
    
    def predict(
        self,
        location_id: Optional[str] = None,
        forecast_hours: int = 8
    ) -> Dict:
        """
        Gọi Model API để lấy predictions.
        
        Args:
            location_id: ID của trạm (string hoặc None cho tất cả)
            forecast_hours: Số giờ cần forecast
        
        Returns:
            Dict với cấu trúc:
            {
                'success': bool,      # True nếu thành công
                'predictions': dict,  # Dữ liệu predictions
                'message': str,       # Thông báo từ API
                'status': str         # Trạng thái ('success', 'error', 'timeout', ...)
            }
        """
        endpoint = f"{self.api_url}/api/forecast"
        
        # Xây dựng query params
        params = self._build_params(location_id)
        
        logger.info(f"[API] POST {endpoint}")
        logger.debug(f"  Params: {params}")
        
        # Thực hiện request với retry
        return self._execute_with_retry(endpoint, params)
    
    def _build_params(self, location_id: Optional[str]) -> Dict:
        """Xây dựng query parameters cho request"""
        params = {}
        
        # Chỉ thêm location_id nếu không phải 'all'
        if location_id is not None and str(location_id).lower() != 'all':
            params['location_id'] = str(location_id)
        
        return params
    
    def _execute_with_retry(self, endpoint: str, params: Dict) -> Dict:
        """
        Thực hiện request với retry mechanism.
        
        Args:
            endpoint: URL endpoint
            params: Query parameters
        
        Returns:
            Response dict
        """
        for attempt in range(1, self.max_retries + 1):
            result = self._make_request(endpoint, params, attempt)
            
            # Nếu thành công hoặc đã hết retry
            if result['success'] or attempt >= self.max_retries:
                return result
            
            # Chờ trước khi retry
            logger.warning(f"  Retrying in {self.retry_delay}s... (Attempt {attempt}/{self.max_retries})")
            time.sleep(self.retry_delay)
        
        # Fallback - không bao giờ đến đây nhưng để đảm bảo
        return self._error_response(
            f'Failed after {self.max_retries} attempts',
            'max_retries_exceeded'
        )
    
    def _make_request(self, endpoint: str, params: Dict, attempt: int) -> Dict:
        """
        Thực hiện một request đơn lẻ.
        
        Args:
            endpoint: URL endpoint
            params: Query parameters
            attempt: Số lần thử hiện tại
        
        Returns:
            Response dict
        """
        try:
            response = requests.post(
                endpoint,
                params=params,
                timeout=self.timeout,
                headers={'Content-Type': 'application/json'}
            )
            
            logger.debug(f"  Response Status: {response.status_code}")
            
            # Xử lý response
            return self._handle_response(response)
            
        except requests.exceptions.Timeout:
            logger.error(f"[TIMEOUT] API timeout after {self.timeout}s")
            return self._error_response(
                f'API timeout after {self.timeout}s',
                'timeout'
            )
            
        except requests.exceptions.ConnectionError:
            logger.error(f"[CONNECTION] Cannot connect to {self.api_url}")
            return self._error_response(
                f'Cannot connect to Model API at {self.api_url}',
                'connection_error'
            )
            
        except Exception as e:
            logger.error(f"[ERROR] Unexpected error: {e}", exc_info=True)
            return self._error_response(str(e), 'error')
    
    def _handle_response(self, response: requests.Response) -> Dict:
        """
        Xử lý response từ API.
        
        Args:
            response: Response object từ requests
        
        Returns:
            Parsed response dict
        """
        # Kiểm tra status code
        if response.status_code != 200:
            logger.error(f"  API Error: {response.text}")
            return self._error_response(
                f"API returned status {response.status_code}",
                'error'
            )
        
        # Parse JSON response
        result = response.json()
        
        status = result.get('status', 'unknown')
        message = result.get('message', 'No message')
        predictions = result.get('predictions')
        
        # Validate predictions
        predictions = self._validate_predictions(predictions)
        
        # Log success
        logger.info(f"[OK] API Response:")
        logger.info(f"  - Status: {status}")
        logger.info(f"  - Message: {message}")
        
        if predictions:
            locations = list(predictions.keys())[:5]
            logger.info(f"  - Locations: {locations}")
        else:
            logger.info(f"  - Locations: [] (no predictions)")
        
        return {
            'success': True,
            'predictions': predictions,
            'message': message,
            'status': status
        }
    
    def _validate_predictions(self, predictions) -> Dict:
        """
        Validate và chuẩn hóa predictions.
        
        Args:
            predictions: Raw predictions từ API
        
        Returns:
            Dict predictions đã validate
        """
        if predictions is None:
            logger.warning("API returned None predictions")
            return {}
        
        if not isinstance(predictions, dict):
            logger.warning(f"Predictions is not a dict: {type(predictions)}")
            return {}
        
        return predictions
    
    def _error_response(self, message: str, status: str) -> Dict:
        """Tạo response lỗi chuẩn hóa"""
        return {
            'success': False,
            'predictions': {},
            'message': message,
            'status': status
        }
    
    ## Health Check & Info Methods ##
    
    def health_check(self) -> bool:
        """
        Kiểm tra Model API có hoạt động không.
        
        Returns:
            True nếu API đang chạy, False nếu không
        """
        try:
            response = requests.get(f"{self.api_url}/", timeout=5)
            
            # Accept 200 và 404 (404 = server đang chạy nhưng route không tồn tại)
            if response.status_code in [200, 404]:
                logger.info("[OK] Model API is running")
                return True
            
            logger.warning(f"[WARNING] Model API returned status {response.status_code}")
            return False
            
        except requests.exceptions.ConnectionError:
            logger.error(f"[ERROR] Cannot connect to Model API at {self.api_url}")
            return False
            
        except Exception as e:
            logger.warning(f"[WARNING] Health check failed: {e}")
            return False
    
    def get_api_info(self) -> Dict:
        """
        Lấy thông tin về Model API.
        
        Returns:
            Dict chứa thông tin API hoặc empty dict nếu failed
        """
        try:
            response = requests.get(f"{self.api_url}/", timeout=5)
            
            if response.status_code == 200:
                return response.json()
            
            return {}
            
        except Exception:
            return {}