"""
AQI Calculator - Tính toán chỉ số chất lượng không khí

Module này cung cấp các phương thức tính toán AQI (Air Quality Index)
dựa trên nồng độ các chất ô nhiễm theo tiêu chuẩn Việt Nam (VN-AQI).
"""

from config import Config


class AQICalculator:
    """
    Lớp tính toán chỉ số AQI từ nồng độ các chất ô nhiễm.
    
    Các chất ô nhiễm được xử lý:
        - PM2.5: Bụi mịn (μg/m³)
        - PM10: Bụi thô (μg/m³)
        - O3: Ozone (μg/m³)
        - NO2: Nitrogen dioxide (μg/m³)
        - SO2: Sulfur dioxide (μg/m³)
        - CO: Carbon monoxide (μg/m³)
    """
    
    # =========================================================================
    # Bảng Breakpoints cho từng chất ô nhiễm
    # Format: (nồng độ_min, nồng độ_max, AQI_min, AQI_max)
    # =========================================================================
    
    PM25_BREAKPOINTS = [
        (0, 15.5, 0, 50),
        (15.5, 35.5, 51, 100),
        (35.5, 55.5, 101, 150),
        (55.5, 150.5, 151, 200),
        (150.5, 250.5, 201, 300),
        (250.5, 500, 301, 500)
    ]
    
    PM10_BREAKPOINTS = [
        (0, 50, 0, 50),
        (50, 100, 51, 100),
        (100, 150, 101, 150),
        (150, 250, 151, 200),
        (250, 350, 201, 300),
        (350, 500, 301, 500)
    ]
    
    O3_BREAKPOINTS = [
        (0, 100, 0, 50),
        (100, 160, 51, 100),
        (160, 215, 101, 150),
        (215, 265, 151, 200),
        (265, 800, 201, 300),
        (800, 1000, 301, 500)
    ]
    
    NO2_BREAKPOINTS = [
        (0, 100, 0, 50),
        (100, 200, 51, 100),
        (200, 700, 101, 150),
        (700, 1200, 151, 200),
        (1200, 2340, 201, 300),
        (2340, 3000, 301, 500)
    ]
    
    SO2_BREAKPOINTS = [
        (0, 125, 0, 50),
        (125, 350, 51, 100),
        (350, 550, 101, 150),
        (550, 1100, 151, 200),
        (1100, 1600, 201, 300),
        (1600, 2000, 301, 500)
    ]
    
    CO_BREAKPOINTS = [
        (0, 5, 0, 50),       # CO tính bằng mg/m³
        (5, 10, 51, 100),
        (10, 15, 101, 150),
        (15, 30, 151, 200),
        (30, 40, 201, 300),
        (40, 50, 301, 500)
    ]
    
    # Mô tả sức khỏe theo ngưỡng AQI
    HEALTH_DESCRIPTIONS = {
        50: "Chất lượng không khí tốt, an toàn cho sức khỏe",
        100: "Chất lượng không khí chấp nhận được",
        150: "Nhóm nhạy cảm nên hạn chế hoạt động ngoài trời",
        200: "Mọi người nên hạn chế ra ngoài",
        300: "Cảnh báo sức khỏe nghiêm trọng",
        500: "Tình trạng khẩn cấp, nguy hiểm cao"
    }
    
    ## Phương thức tính AQI chính ##
    
    @staticmethod
    def calculate_aqi(pollutants: dict) -> int:
        """
        Tính chỉ số AQI tổng hợp từ các chất ô nhiễm.
        
        AQI được tính bằng giá trị lớn nhất của các chỉ số phụ (sub-index).
        
        Args:
            pollutants: Dict chứa nồng độ các chất ô nhiễm
                        {'pm25': float, 'pm10': float, 'o3': float, ...}
        
        Returns:
            Chỉ số AQI (0-500)
        """
        sub_indices = []
        
        # Lấy nồng độ các chất (mặc định = 0 nếu không có)
        pm25 = pollutants.get('pm25', 0)
        pm10 = pollutants.get('pm10', 0)
        o3 = pollutants.get('o3', 0)
        no2 = pollutants.get('no2', 0)
        so2 = pollutants.get('so2', 0)
        co = pollutants.get('co', 0)
        
        # Tính sub-index cho từng chất có giá trị > 0
        if pm25 > 0:
            sub_indices.append(AQICalculator._calculate_subindex(pm25, AQICalculator.PM25_BREAKPOINTS))
        
        if pm10 > 0:
            sub_indices.append(AQICalculator._calculate_subindex(pm10, AQICalculator.PM10_BREAKPOINTS))
        
        if o3 > 0:
            sub_indices.append(AQICalculator._calculate_subindex(o3, AQICalculator.O3_BREAKPOINTS))
        
        if no2 > 0:
            sub_indices.append(AQICalculator._calculate_subindex(no2, AQICalculator.NO2_BREAKPOINTS))
        
        if so2 > 0:
            sub_indices.append(AQICalculator._calculate_subindex(so2, AQICalculator.SO2_BREAKPOINTS))
        
        if co > 0:
            # Chuyển đổi CO từ μg/m³ sang mg/m³
            co_mg = co / 1000.0
            sub_indices.append(AQICalculator._calculate_subindex(co_mg, AQICalculator.CO_BREAKPOINTS))
        
        # AQI = max của tất cả sub-indices
        if not sub_indices:
            return 0
        
        return int(round(max(sub_indices)))
    
    ## Phương thức tính sub-index ##
    
    @staticmethod
    def _calculate_subindex(concentration: float, breakpoints: list) -> float:
        """
        Tính sub-index cho một chất ô nhiễm dựa trên bảng breakpoints.
        
        Công thức nội suy tuyến tính:
            I = ((I_hi - I_lo) / (C_hi - C_lo)) * (C - C_lo) + I_lo
        
        Args:
            concentration: Nồng độ chất ô nhiễm
            breakpoints: Bảng ngưỡng [(C_lo, C_hi, I_lo, I_hi), ...]
        
        Returns:
            Giá trị sub-index
        """
        if concentration < 0:
            return 0
        
        for c_lo, c_hi, i_lo, i_hi in breakpoints:
            if c_lo <= concentration <= c_hi:
                # Nội suy tuyến tính
                index = ((i_hi - i_lo) / (c_hi - c_lo)) * (concentration - c_lo) + i_lo
                return index
        
        # Nếu vượt quá tất cả ngưỡng -> trả về AQI tối đa
        return 500
    
    ## Phương thức phân loại và mô tả ##
    
    @staticmethod
    def get_aqi_level(aqi: int) -> dict:
        """
        Lấy thông tin phân loại AQI (màu sắc, mức độ, khuyến nghị).
        
        Args:
            aqi: Chỉ số AQI
        
        Returns:
            Dict chứa thông tin level từ Config.AQI_THRESHOLDS
        """
        for level_key, level_info in Config.AQI_THRESHOLDS.items():
            if level_info['min'] <= aqi <= level_info['max']:
                return level_info
        
        # Mặc định trả về mức nguy hiểm nhất
        return Config.AQI_THRESHOLDS['hazardous']
    
    @staticmethod
    def get_health_description(aqi: int) -> str:
        """
        Lấy mô tả tác động sức khỏe theo mức AQI.
        
        Args:
            aqi: Chỉ số AQI
        
        Returns:
            Chuỗi mô tả tình trạng sức khỏe
        """
        for threshold, description in AQICalculator.HEALTH_DESCRIPTIONS.items():
            if aqi <= threshold:
                return description
        
        return AQICalculator.HEALTH_DESCRIPTIONS[500]