/* =============================================================================
   AIR QUALITY MONITORING - MAIN JAVASCRIPT
   ============================================================================= */

/* -----------------------------------------------------------------------------
   Configuration
   ----------------------------------------------------------------------------- */

const CONFIG = {
    API_BASE: 'http://127.0.0.1:5000/api',
    CHART_ANIMATION_DURATION: 1000
};

const AQI_LEVELS = {
    good: {
        min: 0, max: 50,
        label: 'Tốt',
        color: '#00e400',
        bgColor: 'rgba(0, 228, 0, 0.15)',
        icon: '😊',
        desc: 'Chất lượng không khí tốt, an toàn cho sức khỏe',
        advice: 'Thời điểm tuyệt vời để hoạt động ngoài trời!'
    },
    moderate: {
        min: 51, max: 100,
        label: 'Trung Bình',
        color: '#ffff00',
        bgColor: 'rgba(255, 255, 0, 0.15)',
        icon: '😐',
        desc: 'Chất lượng không khí chấp nhận được',
        advice: 'Nhóm nhạy cảm nên hạn chế hoạt động ngoài trời kéo dài'
    },
    unhealthySensitive: {
        min: 101, max: 150,
        label: 'Kém',
        color: '#ff7e00',
        bgColor: 'rgba(255, 126, 0, 0.15)',
        icon: '😷',
        desc: 'Nhóm nhạy cảm nên hạn chế hoạt động ngoài trời',
        advice: 'Trẻ em, người già và người bệnh nên ở trong nhà'
    },
    unhealthy: {
        min: 151, max: 200,
        label: 'Xấu',
        color: '#ff0000',
        bgColor: 'rgba(255, 0, 0, 0.15)',
        icon: '😨',
        desc: 'Mọi người bắt đầu bị ảnh hưởng sức khỏe',
        advice: 'Hạn chế ra ngoài, đeo khẩu trang khi cần thiết'
    },
    veryUnhealthy: {
        min: 201, max: 300,
        label: 'Rất Xấu',
        color: '#8f3f97',
        bgColor: 'rgba(143, 63, 151, 0.15)',
        icon: '☠️',
        desc: 'Cảnh báo sức khỏe nghiêm trọng',
        advice: 'Tránh ra ngoài trừ khi thực sự cần thiết'
    },
    hazardous: {
        min: 301, max: 500,
        label: 'Nguy Hại',
        color: '#7e0023',
        bgColor: 'rgba(126, 0, 35, 0.15)',
        icon: '💀',
        desc: 'Tình trạng khẩn cấp, nguy hiểm cao',
        advice: 'Ở trong nhà, đóng cửa sổ, sử dụng máy lọc không khí'
    }
};

/* -----------------------------------------------------------------------------
   Global State
   ----------------------------------------------------------------------------- */

let currentLocationId = 'all';
let charts = { historical: null, forecast: null };
let stationsData = [];

/* -----------------------------------------------------------------------------
   Utility Functions
   ----------------------------------------------------------------------------- */

function formatValue(value, decimals = 2) {
    if (value === undefined || value === null) return '--';
    
    const num = parseFloat(value);
    if (isNaN(num)) return '--';
    
    // Truncate (cắt), không làm tròn
    const multiplier = Math.pow(10, decimals);
    const truncated = Math.floor(num * multiplier) / multiplier;
    
    return truncated.toFixed(decimals);
}

function getAQILevel(aqi) {
    for (let level in AQI_LEVELS) {
        const range = AQI_LEVELS[level];
        if (aqi >= range.min && aqi <= range.max) {
            return range;
        }
    }
    return AQI_LEVELS.hazardous;
}

function formatTime(timestamp) {
    return new Date(timestamp).toLocaleTimeString('vi-VN', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

function formatDateTime(timestamp) {
    return new Date(timestamp).toLocaleString('vi-VN', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

/* -----------------------------------------------------------------------------
   UI Helpers
   ----------------------------------------------------------------------------- */

function showNotification(message, type = 'info') {
    const colors = {
        error: '#ff4444',
        info: '#2196F3',
        success: '#4CAF50'
    };
    const icons = {
        error: 'exclamation-circle',
        info: 'info-circle',
        success: 'check-circle'
    };
    
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 25px;
        background: ${colors[type] || colors.info};
        color: white;
        border-radius: 10px;
        box-shadow: 0 5px 20px rgba(0,0,0,0.3);
        z-index: 10000;
        animation: slideInRight 0.5s ease;
    `;
    notification.innerHTML = `<i class="fas fa-${icons[type] || icons.info}"></i> ${message}`;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'fadeOut 0.5s ease';
        setTimeout(() => notification.remove(), 500);
    }, 3000);
}

function showLoading(elementId, message = 'Đang tải...') {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = `
            <div style="text-align: center; padding: 20px;">
                <i class="fas fa-spinner fa-spin" style="font-size: 2em; color: #667eea;"></i>
                <p style="margin-top: 10px;">${message}</p>
            </div>
        `;
    }
}

function hideLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = '';
    }
}

/* -----------------------------------------------------------------------------
   API Functions
   ----------------------------------------------------------------------------- */

async function loadLocations() {
    try {
        console.log('Loading stations from API...');
        
        const select = document.getElementById('locationSelect');
        if (select) {
            select.innerHTML = '<option value="">Đang tải danh sách trạm...</option>';
        }
        
        const response = await fetch(`${CONFIG.API_BASE}/stations?t=${Date.now()}`, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'Cache-Control': 'no-cache'
            }
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const data = await response.json();
        console.log('Raw stations response:', data);
        
        // Parse response
        let stationsData;
        if (Array.isArray(data)) {
            stationsData = data;
        } else if (data.stations && Array.isArray(data.stations)) {
            stationsData = data.stations;
        } else if (data.data && Array.isArray(data.data)) {
            stationsData = data.data;
        } else {
            stationsData = [];
        }
        
        if (!select) {
            console.error('locationSelect element not found');
            return;
        }
        
        select.innerHTML = '<option value="all">Toàn thành phố</option>';
        
        if (stationsData.length === 0) {
            console.error('No stations data received');
            select.innerHTML = '<option value="">Không có dữ liệu trạm</option>';
            showNotification('Không thể tải danh sách trạm', 'error');
            return;
        }
        
        stationsData.forEach(station => {
            const option = document.createElement('option');
            option.value = station.id;
            option.textContent = station.name;
            select.appendChild(option);
        });
        
        console.log(`Loaded ${stationsData.length} stations`);
        showNotification(`Đã tải ${stationsData.length} trạm quan trắc`, 'success');
        
    } catch (error) {
        console.error('Error loading stations:', error);
        const select = document.getElementById('locationSelect');
        if (select) {
            select.innerHTML = '<option value="">Lỗi tải danh sách trạm</option>';
        }
        showNotification('Không thể kết nối tới server', 'error');
    }
}

async function fetchCurrentData() {
    try {
        let url = `${CONFIG.API_BASE}/current?t=${Date.now()}`;
        if (currentLocationId && currentLocationId !== 'all') {
            url += `&location_id=${currentLocationId}`;
        }
        
        console.log('Fetching current data:', url);
        
        const response = await fetch(url, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'Cache-Control': 'no-cache'
            }
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        console.log('Current data received:', data);
        
        updateCurrentDisplay(data);
        checkAlert(data);
        
    } catch (error) {
        console.error('Error fetching current data:', error);
        showNotification('Không thể tải dữ liệu hiện tại', 'error');
    }
}

async function fetchHistoricalData() {
    try {
        let url = `${CONFIG.API_BASE}/history?t=${Date.now()}`;
        if (currentLocationId && currentLocationId !== 'all') {
            url += `&location_id=${currentLocationId}`;
        }
        
        console.log('Fetching historical data:', url);
        
        const response = await fetch(url, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'Cache-Control': 'no-cache'
            }
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        console.log('Historical data received:', data.length, 'records');
        
        updateHistoricalChart(data);
        
    } catch (error) {
        console.error('Error fetching historical data:', error);
        showNotification('Không thể tải dữ liệu lịch sử', 'error');
    }
}

async function fetchForecastData() {
    try {
        let url = `${CONFIG.API_BASE}/forecast?t=${Date.now()}`;
        if (currentLocationId && currentLocationId !== 'all') {
            url += `&location_id=${currentLocationId}`;
        }
        
        console.log('Fetching forecast data:', url);
        
        const response = await fetch(url, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'Cache-Control': 'no-cache'
            }
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        console.log('Forecast data received:', data);
        
        const predictions = data.predictions || data;
        
        if (!Array.isArray(predictions) || predictions.length === 0) {
            console.warn('No forecast data');
            return;
        }
        
        updateForecastChart(predictions);
        updateForecastTable(predictions);
        
    } catch (error) {
        console.error('Error fetching forecast data:', error);
        showNotification('Không thể tải dữ liệu dự báo', 'error');
    }
}

/* -----------------------------------------------------------------------------
   Display Update Functions
   ----------------------------------------------------------------------------- */

function updateCurrentDisplay(data) {
    console.log('Updating display with:', data);
    
    const level = getAQILevel(data.aqi);
    
    // Update main AQI display
    const aqiMain = document.getElementById('aqiMain');
    if (aqiMain) {
        aqiMain.style.background = `linear-gradient(135deg, ${level.bgColor}, ${level.color}22)`;
    }
    
    const aqiIcon = document.getElementById('aqiIcon');
    const aqiValue = document.getElementById('aqiValue');
    const aqiLevel = document.getElementById('aqiLevel');
    const aqiDesc = document.getElementById('aqiDesc');
    
    if (aqiIcon) aqiIcon.textContent = level.icon;
    if (aqiValue) {
        aqiValue.textContent = data.aqi;
        aqiValue.style.color = level.color;
    }
    if (aqiLevel) {
        aqiLevel.textContent = level.label;
        aqiLevel.style.color = level.color;
    }
    if (aqiDesc) aqiDesc.textContent = level.desc;
    
    // Update time
    const updateTime = document.getElementById('updateTime');
    if (updateTime) {
        updateTime.innerHTML = `<i class="fas fa-clock"></i> Cập nhật: ${formatDateTime(data.timestamp)}`;
    }
    
    // Update pollutants
    const pollutants = {
        'pm25': data.pm25,
        'pm10': data.pm10,
        'o3': data.o3,
        'no2': data.no2,
        'so2': data.so2,
        'co': data.co
    };
    
    Object.entries(pollutants).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = formatValue(value, 2);
        }
    });
    
    // Update weather
    const tempEl = document.getElementById('temp');
    const pressureEl = document.getElementById('pressure');
    const humidityEl = document.getElementById('humidity');
    const windSpeedEl = document.getElementById('windSpeed');
    
    if (tempEl) tempEl.textContent = formatValue(data.temp, 2);
    if (pressureEl) pressureEl.textContent = formatValue(data.pressure, 2);
    if (humidityEl) humidityEl.textContent = formatValue(data.humidity, 2);
    if (windSpeedEl) windSpeedEl.textContent = formatValue(data.wind_speed, 2);
    
    console.log('Display updated successfully');
}

function checkAlert(data) {
    const alertBanner = document.getElementById('alertBanner');
    const alertMessage = document.getElementById('alertMessage');
    
    if (!alertBanner || !alertMessage) return;
    
    const level = getAQILevel(data.aqi);
    
    if (data.aqi > 150) {
        alertBanner.style.display = 'block';
        alertBanner.style.background = `linear-gradient(135deg, ${level.color}, ${level.color}dd)`;
        alertMessage.innerHTML = `
            <strong>${level.label} - AQI: ${data.aqi}</strong><br>
            <small>${level.advice}</small>
        `;
    } else {
        alertBanner.style.display = 'none';
    }
}

/* -----------------------------------------------------------------------------
   Chart Functions
   ----------------------------------------------------------------------------- */

function createChartTooltipCallback() {
    return {
        label: function(context) {
            let label = context.dataset.label || '';
            if (label) label += ': ';
            
            if (context.parsed.y !== null) {
                const value = context.parsed.y;
                const truncated = Math.floor(value * 100) / 100;
                label += truncated.toFixed(2);
            }
            return label;
        }
    };
}

function updateHistoricalChart(data) {
    const ctx = document.getElementById('histChart');
    if (!ctx) return;
    
    if (charts.historical) {
        charts.historical.destroy();
    }
    
    const alertLine150 = new Array(data.length).fill(150);
    
    charts.historical = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.map(d => formatTime(d.timestamp)),
            datasets: [
                {
                    label: 'AQI',
                    data: data.map(d => d.aqi),
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.15)',
                    tension: 0.4,
                    fill: true,
                    borderWidth: 4,
                    pointRadius: 5,
                    pointHoverRadius: 7,
                    pointBackgroundColor: '#667eea',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: '#667eea',
                    pointHoverBorderWidth: 3,
                    yAxisID: 'y'
                },
                {
                    label: 'Ngưỡng Cảnh Báo (150)',
                    data: alertLine150,
                    borderColor: '#ff0000',
                    borderWidth: 2,
                    borderDash: [10, 5],
                    pointRadius: 0,
                    fill: false,
                    yAxisID: 'y'
                },
                {
                    label: 'PM2.5 (µg/m³)',
                    data: data.map(d => d.pm25),
                    borderColor: '#ff6b6b',
                    backgroundColor: 'rgba(255, 107, 107, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    pointBackgroundColor: '#ff6b6b',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    yAxisID: 'y'
                },
                {
                    label: 'PM10 (µg/m³)',
                    data: data.map(d => d.pm10),
                    borderColor: '#ffa502',
                    backgroundColor: 'rgba(255, 165, 2, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    pointBackgroundColor: '#ffa502',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    yAxisID: 'y'
                },
                {
                    label: 'O₃ (µg/m³)',
                    data: data.map(d => d.o3),
                    borderColor: '#4ecdc4',
                    backgroundColor: 'rgba(78, 205, 196, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 3,
                    pointHoverRadius: 5,
                    pointBackgroundColor: '#4ecdc4',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    yAxisID: 'y'
                },
                {
                    label: 'NO₂ (µg/m³)',
                    data: data.map(d => d.no2),
                    borderColor: '#95a5a6',
                    backgroundColor: 'rgba(149, 165, 166, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 3,
                    pointHoverRadius: 5,
                    pointBackgroundColor: '#95a5a6',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    yAxisID: 'y'
                },
                {
                    label: 'SO₂ (µg/m³)',
                    data: data.map(d => d.so2),
                    borderColor: '#e67e22',
                    backgroundColor: 'rgba(230, 126, 34, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 3,
                    pointHoverRadius: 5,
                    pointBackgroundColor: '#e67e22',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    yAxisID: 'y'
                },
                {
                    label: 'CO (µg/m³)',
                    data: data.map(d => d.co),
                    borderColor: '#34495e',
                    backgroundColor: 'rgba(52, 73, 94, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 3,
                    pointHoverRadius: 5,
                    pointBackgroundColor: '#34495e',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    yAxisID: 'y1'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: {
                        font: { size: 12, weight: 'bold' },
                        padding: 15,
                        usePointStyle: true,
                        boxWidth: 10,
                        boxHeight: 10
                    }
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    backgroundColor: 'rgba(0,0,0,0.85)',
                    padding: 15,
                    titleFont: { size: 14, weight: 'bold' },
                    bodyFont: { size: 13 },
                    cornerRadius: 8,
                    displayColors: true,
                    callbacks: createChartTooltipCallback()
                }
            },
            scales: {
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'AQI & µg/m³',
                        font: { size: 13, weight: 'bold' },
                        color: '#667eea'
                    },
                    grid: { color: 'rgba(0, 0, 0, 0.05)', lineWidth: 1 },
                    ticks: { font: { size: 11 }, color: '#666' }
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'CO (µg/m³)',
                        font: { size: 13, weight: 'bold' },
                        color: '#34495e'
                    },
                    grid: { drawOnChartArea: false },
                    ticks: { font: { size: 11 }, color: '#666' }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Thời gian',
                        font: { size: 13, weight: 'bold' },
                        color: '#667eea'
                    },
                    grid: { color: 'rgba(0, 0, 0, 0.05)', lineWidth: 1 },
                    ticks: { font: { size: 11 }, color: '#666', maxRotation: 45, minRotation: 0 }
                }
            },
            animation: { duration: CONFIG.CHART_ANIMATION_DURATION, easing: 'easeInOutQuart' }
        }
    });
}

function updateForecastChart(data) {
    const ctx = document.getElementById('foreChart');
    if (!ctx) return;
    
    if (charts.forecast) {
        charts.forecast.destroy();
    }
    
    const alertLine150 = new Array(data.length).fill(150);
    
    charts.forecast = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.map(d => d.time_display || d.hour),
            datasets: [
                {
                    label: 'Dự báo AQI',
                    data: data.map(d => d.aqi),
                    borderColor: '#764ba2',
                    backgroundColor: 'rgba(118, 75, 162, 0.2)',
                    tension: 0.4,
                    fill: true,
                    borderWidth: 4,
                    pointRadius: 6,
                    pointHoverRadius: 8,
                    pointBackgroundColor: '#764ba2',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: '#764ba2',
                    pointHoverBorderWidth: 3
                },
                {
                    label: 'Ngưỡng Cảnh Báo (150)',
                    data: alertLine150,
                    borderColor: '#ff0000',
                    borderWidth: 2,
                    borderDash: [10, 5],
                    pointRadius: 0,
                    fill: false
                },
                {
                    label: 'Dự báo PM2.5',
                    data: data.map(d => d.pm25),
                    borderColor: '#ff6b6b',
                    backgroundColor: 'rgba(255, 107, 107, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 5,
                    pointHoverRadius: 7,
                    pointBackgroundColor: '#ff6b6b',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2
                },
                {
                    label: 'Dự báo PM10',
                    data: data.map(d => d.pm10),
                    borderColor: '#ffa502',
                    backgroundColor: 'rgba(255, 165, 2, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    pointBackgroundColor: '#ffa502',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2
                },
                {
                    label: 'Dự báo O₃',
                    data: data.map(d => d.o3),
                    borderColor: '#4ecdc4',
                    backgroundColor: 'rgba(78, 205, 196, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    pointBackgroundColor: '#4ecdc4',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2
                },
                {
                    label: 'Dự báo NO₂',
                    data: data.map(d => d.no2),
                    borderColor: '#95a5a6',
                    backgroundColor: 'rgba(149, 165, 166, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    pointBackgroundColor: '#95a5a6',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2
                },
                {
                    label: 'Dự báo SO₂',
                    data: data.map(d => d.so2),
                    borderColor: '#e67e22',
                    backgroundColor: 'rgba(230, 126, 34, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    pointBackgroundColor: '#e67e22',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2
                },
                {
                    label: 'Dự báo CO',
                    data: data.map(d => d.co),
                    borderColor: '#34495e',
                    backgroundColor: 'rgba(52, 73, 94, 0.1)',
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    pointBackgroundColor: '#34495e',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: {
                        font: { size: 12, weight: 'bold' },
                        padding: 15,
                        usePointStyle: true,
                        boxWidth: 10,
                        boxHeight: 10
                    }
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    backgroundColor: 'rgba(0,0,0,0.85)',
                    padding: 15,
                    titleFont: { size: 14, weight: 'bold' },
                    bodyFont: { size: 13 },
                    cornerRadius: 8,
                    displayColors: true,
                    callbacks: createChartTooltipCallback()
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Giá trị dự báo (µg/m³)',
                        font: { size: 13, weight: 'bold' },
                        color: '#764ba2'
                    },
                    grid: { color: 'rgba(0, 0, 0, 0.05)', lineWidth: 1 },
                    ticks: { font: { size: 11 }, color: '#666' }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Thời gian',
                        font: { size: 13, weight: 'bold' },
                        color: '#764ba2'
                    },
                    grid: { color: 'rgba(0, 0, 0, 0.05)', lineWidth: 1 },
                    ticks: { font: { size: 11 }, color: '#666' }
                }
            },
            animation: { duration: CONFIG.CHART_ANIMATION_DURATION, easing: 'easeInOutQuart' }
        }
    });
}

function updateForecastTable(data) {
    const tbody = document.getElementById('foreTable');
    if (!tbody) return;
    
    tbody.innerHTML = data.map((d, i) => {
        const level = getAQILevel(d.aqi);
        const timeDisplay = d.full_display || d.time_display || d.hour || `+${i+1}h`;
        
        return `
            <tr style="animation: fadeInUp 0.5s ease ${i * 0.05}s backwards;">
                <td><strong><i class="fas fa-clock"></i> ${timeDisplay}</strong></td>
                <td style="color: ${level.color}; font-weight: bold; font-size: 1.2em;">${d.aqi}</td>
                <td>${formatValue(d.pm25, 2)}</td>
                <td>${formatValue(d.pm10, 2)}</td>
                <td>${formatValue(d.o3, 2)}</td>
                <td>${formatValue(d.no2, 2)}</td>
                <td>${formatValue(d.so2, 2)}</td>
                <td>${formatValue(d.co, 2)}</td>
                <td>
                    <span style="
                        background: ${level.bgColor};
                        color: ${level.color};
                        padding: 6px 14px;
                        border-radius: 20px;
                        font-weight: bold;
                        border: 2px solid ${level.color};
                        display: inline-block;
                    ">
                        ${level.icon} ${level.label}
                    </span>
                </td>
            </tr>
        `;
    }).join('');
}

/* -----------------------------------------------------------------------------
   Main Functions
   ----------------------------------------------------------------------------- */

async function updateAllData() {
    console.log('Updating all data for location:', currentLocationId);
    
    if (charts.historical) charts.historical.destroy();
    if (charts.forecast) charts.forecast.destroy();
    
    await Promise.allSettled([
        fetchCurrentData(),
        fetchHistoricalData(),
        fetchForecastData()
    ]);
    
    console.log('All data updated');
}

async function initialize() {
    console.log('Initializing Air Quality App...');
    console.log('API Base:', CONFIG.API_BASE);
    
    try {
        await loadLocations();
        await updateAllData();
        
        console.log('App initialized');
        showNotification('Ứng dụng đã sẵn sàng!', 'success');
        
    } catch (error) {
        console.error('Init error:', error);
        showNotification('Lỗi khởi tạo ứng dụng!', 'error');
    }
}

/* -----------------------------------------------------------------------------
   Event Listeners
   ----------------------------------------------------------------------------- */

document.addEventListener('DOMContentLoaded', function() {
    const locationSelect = document.getElementById('locationSelect');
    
    if (locationSelect) {
        locationSelect.addEventListener('change', async function(e) {
            const newLocationId = e.target.value;
            
            console.log('Location changed:', currentLocationId, '→', newLocationId);
            
            if (newLocationId === currentLocationId) return;
            
            currentLocationId = newLocationId;
            showNotification('Đang tải dữ liệu...', 'info');
            
            try {
                await updateAllData();
                showNotification('Dữ liệu đã được cập nhật!', 'success');
            } catch (error) {
                console.error('Error:', error);
                showNotification('Lỗi khi tải dữ liệu!', 'error');
            }
        });
    }
});

// Initialize app
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initialize);
} else {
    initialize();
}

/* -----------------------------------------------------------------------------
   Dynamic Styles
   ----------------------------------------------------------------------------- */

const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    @keyframes fadeOut {
        from { opacity: 1; }
        to { opacity: 0; }
    }
    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
    }
`;
document.head.appendChild(style);