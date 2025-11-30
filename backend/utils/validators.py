class Validator:
    
    @staticmethod
    def validate_location_id(location_id):
        if location_id is None or location_id == '':
            return False, "Location ID is required"
        
        if location_id == 'all':
            return True, None
        
        try:
            loc_id = int(location_id)
            if loc_id < 0:
                return False, "Location ID must be positive"
            return True, None
        except (ValueError, TypeError):
            return False, "Location ID must be a valid integer or 'all'"
    
    @staticmethod
    def validate_hours(hours, min_val=1, max_val=168):
        try:
            h = int(hours)
            if h < min_val or h > max_val:
                return False, f"Hours must be between {min_val} and {max_val}"
            return True, None
        except (ValueError, TypeError):
            return False, "Hours must be a valid integer"
    
    @staticmethod
    def validate_pollutant_value(value, pollutant_name, min_val=0, max_val=10000):
        try:
            val = float(value)
            if val < min_val or val > max_val:
                return False, f"{pollutant_name} must be between {min_val} and {max_val}"
            return True, None
        except (ValueError, TypeError):
            return False, f"{pollutant_name} must be a valid number"
    
    @staticmethod
    def validate_pollutant_data(data: dict):
        required_fields = ['pm25', 'pm10', 'o3', 'no2', 'so2', 'co']
        
        for field in required_fields:
            if field not in data:
                return False, f"Missing required field: {field}"
            
            valid, error = Validator.validate_pollutant_value(
                data[field], 
                field.upper(),
                min_val=0,
                max_val=5000 if field == 'co' else 1000
            )
            
            if not valid:
                return False, error
        
        return True, None
    
    @staticmethod
    def sanitize_location_id(location_id):
        if location_id == 'all' or location_id is None:
            return 'all'
        try:
            return int(location_id)
        except (ValueError, TypeError):
            return None