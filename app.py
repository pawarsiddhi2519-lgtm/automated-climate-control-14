"""
Automated Climate Control System
A comprehensive Python application for managing and monitoring climate conditions
"""

import json
import threading
import time
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify
from enum import Enum
import math


# Enums for system modes and states
class ACMode(Enum):
    COOL = "cool"
    HEAT = "heat"
    AUTO = "auto"
    FAN_ONLY = "fan"
    DRY = "dry"


class FanSpeed(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    AUTO = 4


# Climate Control Core System
class ClimateControl:
    """Main climate control system class"""
    
    def __init__(self):
        # Environmental parameters
        self.current_temp = 22.0  # Current temperature in Celsius
        self.target_temp = 22.0   # Target temperature
        self.current_humidity = 45.0  # Current humidity %
        self.target_humidity = 50.0   # Target humidity %
        
        # System parameters
        self.ac_mode = ACMode.AUTO
        self.fan_speed = FanSpeed.AUTO
        self.is_power_on = False
        self.is_compressor_running = False
        
        # Advanced features
        self.eco_mode = False
        self.sleep_mode = False
        self.air_purifier_on = False
        
        # Sensor readings
        self.air_quality = 85  # Air quality index (0-100)
        self.co2_level = 400  # ppm
        self.energy_consumption = 0  # Watts
        
        # History and stats
        self.temperature_history = []
        self.humidity_history = []
        self.operation_log = []
        self.total_energy_used = 0.0  # kWh
        
        # Simulation parameters
        self.ambient_temp = 30.0  # Ambient temperature
        self.is_running = True
        self.simulation_thread = None
        
    def start_simulation(self):
        """Start the climate simulation thread"""
        if self.simulation_thread is None or not self.simulation_thread.is_alive():
            self.simulation_thread = threading.Thread(target=self._simulate_climate, daemon=True)
            self.simulation_thread.start()
    
    def _simulate_climate(self):
        """Simulate climate changes based on system state"""
        while self.is_running:
            try:
                if self.is_power_on:
                    self._update_temperature()
                    self._update_humidity()
                    self._update_energy()
                    self._log_readings()
                
                time.sleep(2)  # Update every 2 seconds
            except Exception as e:
                print(f"Simulation error: {e}")
    
    def _update_temperature(self):
        """Update temperature based on system operation"""
        temp_diff = self.target_temp - self.current_temp
        
        if self.is_compressor_running:
            if self.ac_mode == ACMode.COOL:
                adjustment = -0.5 if abs(temp_diff) > 1 else -0.2
            elif self.ac_mode == ACMode.HEAT:
                adjustment = 0.5 if temp_diff > 1 else 0.2
            elif self.ac_mode == ACMode.AUTO:
                adjustment = -0.5 if temp_diff < -1 else (0.5 if temp_diff > 1 else -0.1)
            else:
                adjustment = 0
            
            self.current_temp += adjustment
            
            # Limit to reasonable bounds
            self.current_temp = max(16, min(32, self.current_temp))
        else:
            # Gradual drift towards ambient if not running
            drift = (self.ambient_temp - self.current_temp) * 0.02
            self.current_temp += drift
        
        # Update compressor state
        self._update_compressor_state()
    
    def _update_compressor_state(self):
        """Update compressor running state based on target temperature"""
        temp_threshold = 0.5
        
        if self.ac_mode == ACMode.COOL:
            self.is_compressor_running = self.current_temp > (self.target_temp + temp_threshold)
        elif self.ac_mode == ACMode.HEAT:
            self.is_compressor_running = self.current_temp < (self.target_temp - temp_threshold)
        elif self.ac_mode == ACMode.AUTO:
            if abs(self.current_temp - self.target_temp) > 1:
                self.is_compressor_running = True
            elif abs(self.current_temp - self.target_temp) < 0.2:
                self.is_compressor_running = False
    
    def _update_humidity(self):
        """Update humidity based on system operation"""
        if self.ac_mode == ACMode.DRY or (self.ac_mode == ACMode.COOL and self.is_compressor_running):
            # Cooling reduces humidity
            humidity_change = -0.3 if self.current_humidity > self.target_humidity else 0.1
        elif self.ac_mode == ACMode.HEAT and self.is_compressor_running:
            # Heating increases humidity
            humidity_change = 0.2
        else:
            humidity_change = (self.target_humidity - self.current_humidity) * 0.01
        
        self.current_humidity = max(20, min(95, self.current_humidity + humidity_change))
    
    def _update_energy(self):
        """Update energy consumption"""
        if self.is_power_on:
            base_power = 100  # Base power in watts
            
            if self.is_compressor_running:
                base_power += 800  # Compressor uses significant power
            
            if self.fan_speed == FanSpeed.LOW:
                base_power += 50
            elif self.fan_speed == FanSpeed.MEDIUM:
                base_power += 150
            elif self.fan_speed == FanSpeed.HIGH:
                base_power += 300
            elif self.fan_speed == FanSpeed.AUTO:
                base_power += 100
            
            if self.air_purifier_on:
                base_power += 80
            
            if self.eco_mode:
                base_power *= 0.7
            
            self.energy_consumption = base_power
            self.total_energy_used += (base_power / 3600) / 1000  # Convert to kWh
    
    def _log_readings(self):
        """Log current readings"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.temperature_history.append({
            "time": timestamp,
            "temp": round(self.current_temp, 2)
        })
        self.humidity_history.append({
            "time": timestamp,
            "humidity": round(self.current_humidity, 2)
        })
        
        # Keep only last 100 readings
        if len(self.temperature_history) > 100:
            self.temperature_history.pop(0)
        if len(self.humidity_history) > 100:
            self.humidity_history.pop(0)
    
    def power_on(self):
        """Turn on the system"""
        self.is_power_on = True
        self.operation_log.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] System powered ON")
        self.start_simulation()
    
    def power_off(self):
        """Turn off the system"""
        self.is_power_on = False
        self.is_compressor_running = False
        self.operation_log.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] System powered OFF")
    
    def set_target_temperature(self, temp):
        """Set target temperature"""
        self.target_temp = max(16, min(32, float(temp)))
        self.operation_log.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Target temp set to {self.target_temp}°C")
    
    def set_ac_mode(self, mode):
        """Set AC mode"""
        try:
            self.ac_mode = ACMode(mode)
            self.operation_log.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Mode changed to {mode}")
        except ValueError:
            pass
    
    def set_fan_speed(self, speed):
        """Set fan speed"""
        try:
            speed_map = {"low": FanSpeed.LOW, "medium": FanSpeed.MEDIUM, 
                        "high": FanSpeed.HIGH, "auto": FanSpeed.AUTO}
            self.fan_speed = speed_map.get(speed, FanSpeed.AUTO)
            self.operation_log.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Fan speed set to {speed}")
        except:
            pass
    
    def toggle_eco_mode(self):
        """Toggle eco mode"""
        self.eco_mode = not self.eco_mode
        status = "enabled" if self.eco_mode else "disabled"
        self.operation_log.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Eco mode {status}")
    
    def toggle_sleep_mode(self):
        """Toggle sleep mode"""
        self.sleep_mode = not self.sleep_mode
        if self.sleep_mode:
            self.target_temp = self.current_temp - 1
        self.operation_log.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Sleep mode {'ON' if self.sleep_mode else 'OFF'}")
    
    def toggle_air_purifier(self):
        """Toggle air purifier"""
        self.air_purifier_on = not self.air_purifier_on
        self.operation_log.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Air purifier {'ON' if self.air_purifier_on else 'OFF'}")
    
    def set_ambient_temperature(self, temp):
        """Set ambient (outdoor) temperature"""
        self.ambient_temp = float(temp)
    
    def get_status(self):
        """Get complete system status"""
        return {
            "power": self.is_power_on,
            "current_temp": round(self.current_temp, 2),
            "target_temp": self.target_temp,
            "current_humidity": round(self.current_humidity, 2),
            "target_humidity": self.target_humidity,
            "ac_mode": self.ac_mode.value,
            "fan_speed": self.fan_speed.name.lower(),
            "compressor_running": self.is_compressor_running,
            "eco_mode": self.eco_mode,
            "sleep_mode": self.sleep_mode,
            "air_purifier": self.air_purifier_on,
            "air_quality": self.air_quality,
            "co2_level": self.co2_level,
            "energy_consumption": round(self.energy_consumption, 2),
            "total_energy_used": round(self.total_energy_used, 4),
            "ambient_temp": self.ambient_temp,
            "temp_history": self.temperature_history[-20:],
            "humidity_history": self.humidity_history[-20:]
        }


# Flask Application
app = Flask(__name__)
climate_control = ClimateControl()


@app.route('/')
def index():
    """Serve the main HTML interface"""
    return render_template_string(HTML_TEMPLATE)


@app.route('/api/status', methods=['GET'])
def get_status():
    """API endpoint to get current status"""
    return jsonify(climate_control.get_status())


@app.route('/api/power', methods=['POST'])
def toggle_power():
    """API endpoint to toggle power"""
    data = request.json
    if data.get('power'):
        climate_control.power_on()
    else:
        climate_control.power_off()
    return jsonify({"success": True, "status": climate_control.get_status()})


@app.route('/api/temperature', methods=['POST'])
def set_temperature():
    """API endpoint to set target temperature"""
    data = request.json
    climate_control.set_target_temperature(data.get('temperature', 22))
    return jsonify({"success": True, "status": climate_control.get_status()})


@app.route('/api/mode', methods=['POST'])
def set_mode():
    """API endpoint to set AC mode"""
    data = request.json
    climate_control.set_ac_mode(data.get('mode', 'auto'))
    return jsonify({"success": True, "status": climate_control.get_status()})


@app.route('/api/fan', methods=['POST'])
def set_fan():
    """API endpoint to set fan speed"""
    data = request.json
    climate_control.set_fan_speed(data.get('speed', 'auto'))
    return jsonify({"success": True, "status": climate_control.get_status()})


@app.route('/api/eco', methods=['POST'])
def toggle_eco():
    """API endpoint to toggle eco mode"""
    climate_control.toggle_eco_mode()
    return jsonify({"success": True, "status": climate_control.get_status()})


@app.route('/api/sleep', methods=['POST'])
def toggle_sleep():
    """API endpoint to toggle sleep mode"""
    climate_control.toggle_sleep_mode()
    return jsonify({"success": True, "status": climate_control.get_status()})


@app.route('/api/purifier', methods=['POST'])
def toggle_purifier():
    """API endpoint to toggle air purifier"""
    climate_control.toggle_air_purifier()
    return jsonify({"success": True, "status": climate_control.get_status()})


@app.route('/api/ambient', methods=['POST'])
def set_ambient():
    """API endpoint to set ambient temperature"""
    data = request.json
    climate_control.set_ambient_temperature(data.get('ambient_temp', 30))
    return jsonify({"success": True, "status": climate_control.get_status()})


# HTML Template with embedded CSS and JS
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Automated Climate Control System</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
        }

        header {
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }

        header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.3);
        }

        header p {
            font-size: 1.1em;
            opacity: 0.9;
        }

        .main-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 20px;
        }

        .card {
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }

        .card:hover {
            transform: translateY(-5px);
            box-shadow: 0 15px 50px rgba(0, 0, 0, 0.15);
        }

        .card h2 {
            color: #333;
            margin-bottom: 20px;
            font-size: 1.5em;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }

        .control-section {
            margin-bottom: 20px;
        }

        .control-label {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
            color: #555;
            font-weight: 600;
        }

        .temp-display {
            font-size: 3em;
            text-align: center;
            color: #667eea;
            margin: 20px 0;
            font-weight: bold;
        }

        .temp-unit {
            font-size: 0.4em;
        }

        .slider {
            width: 100%;
            height: 8px;
            border-radius: 5px;
            background: #ddd;
            outline: none;
            -webkit-appearance: none;
            cursor: pointer;
        }

        .slider::-webkit-slider-thumb {
            -webkit-appearance: none;
            appearance: none;
            width: 20px;
            height: 20px;
            border-radius: 50%;
            background: #667eea;
            cursor: pointer;
            box-shadow: 0 2px 5px rgba(102, 126, 234, 0.4);
        }

        .slider::-moz-range-thumb {
            width: 20px;
            height: 20px;
            border-radius: 50%;
            background: #667eea;
            cursor: pointer;
            border: none;
            box-shadow: 0 2px 5px rgba(102, 126, 234, 0.4);
        }

        .button-group {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin-top: 15px;
        }

        .button {
            padding: 12px 20px;
            border: none;
            border-radius: 8px;
            font-size: 1em;
            cursor: pointer;
            transition: all 0.3s ease;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .btn-primary {
            background: #667eea;
            color: white;
        }

        .btn-primary:hover {
            background: #5568d3;
            box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
        }

        .btn-primary.active {
            background: #764ba2;
        }

        .btn-secondary {
            background: #f0f0f0;
            color: #333;
            border: 2px solid #ddd;
        }

        .btn-secondary:hover {
            background: #e8e8e8;
            border-color: #667eea;
        }

        .btn-secondary.active {
            background: #667eea;
            color: white;
            border-color: #667eea;
        }

        .power-toggle {
            display: flex;
            justify-content: center;
            margin: 20px 0;
        }

        .toggle-switch {
            position: relative;
            display: inline-block;
            width: 70px;
            height: 40px;
        }

        .toggle-switch input {
            opacity: 0;
            width: 0;
            height: 0;
        }

        .toggle-slider {
            position: absolute;
            cursor: pointer;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-color: #ccc;
            transition: 0.4s;
            border-radius: 40px;
        }

        .toggle-slider:before {
            position: absolute;
            content: "";
            height: 32px;
            width: 32px;
            left: 4px;
            bottom: 4px;
            background-color: white;
            transition: 0.4s;
            border-radius: 50%;
        }

        input:checked + .toggle-slider {
            background-color: #667eea;
        }

        input:checked + .toggle-slider:before {
            transform: translateX(30px);
        }

        .status-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            margin-top: 20px;
        }

        .status-item {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 10px;
            text-align: center;
            border-left: 4px solid #667eea;
        }

        .status-item-label {
            color: #666;
            font-size: 0.9em;
            margin-bottom: 8px;
        }

        .status-item-value {
            color: #667eea;
            font-size: 1.5em;
            font-weight: bold;
        }

        .chart-container {
            position: relative;
            height: 250px;
            margin-top: 20px;
            background: #f8f9fa;
            border-radius: 10px;
            padding: 15px;
        }

        .log-container {
            height: 200px;
            overflow-y: auto;
            background: #f8f9fa;
            border-radius: 10px;
            padding: 15px;
            font-size: 0.9em;
            line-height: 1.6;
        }

        .log-entry {
            padding: 8px;
            border-bottom: 1px solid #e0e0e0;
            color: #555;
        }

        .log-entry:last-child {
            border-bottom: none;
        }

        .mode-buttons {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 10px;
            margin-top: 15px;
        }

        .fan-buttons {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 10px;
            margin-top: 15px;
        }

        .feature-buttons {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 10px;
            margin-top: 15px;
        }

        @media (max-width: 1024px) {
            .main-grid {
                grid-template-columns: 1fr;
            }

            .mode-buttons {
                grid-template-columns: repeat(3, 1fr);
            }

            header h1 {
                font-size: 2em;
            }
        }

        .energy-stats {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            margin-top: 20px;
        }

        .stat-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
        }

        .stat-value {
            font-size: 2em;
            font-weight: bold;
            margin-bottom: 5px;
        }

        .stat-label {
            font-size: 0.9em;
            opacity: 0.9;
        }

        .indicator {
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
        }

        .indicator.active {
            background: #4caf50;
            animation: pulse 2s infinite;
        }

        .indicator.inactive {
            background: #ccc;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }

        .disabled {
            opacity: 0.5;
            cursor: not-allowed;
            pointer-events: none;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🌡️ Climate Control System</h1>
            <p>Smart Automated Environmental Management</p>
        </header>

        <div class="main-grid">
            <!-- Main Control Panel -->
            <div class="card">
                <h2>Main Control</h2>
                
                <div class="power-toggle">
                    <label class="toggle-switch">
                        <input type="checkbox" id="powerToggle">
                        <span class="toggle-slider"></span>
                    </label>
                </div>
                <p style="text-align: center; color: #666; margin-top: -10px;">Power</p>

                <div class="control-section">
                    <div class="control-label">
                        <span>Temperature</span>
                        <span id="tempValue">22°C</span>
                    </div>
                    <input type="range" id="tempSlider" class="slider" min="16" max="32" value="22">
                </div>

                <div class="control-section">
                    <div class="control-label">
                        <span>Ambient Temperature</span>
                        <span id="ambientValue">30°C</span>
                    </div>
                    <input type="range" id="ambientSlider" class="slider" min="15" max="45" value="30">
                </div>

                <div class="control-section">
                    <label class="control-label">Mode</label>
                    <div class="mode-buttons">
                        <button class="button btn-secondary active" data-mode="cool">❄️ Cool</button>
                        <button class="button btn-secondary" data-mode="heat">🔥 Heat</button>
                        <button class="button btn-secondary" data-mode="auto">🔄 Auto</button>
                        <button class="button btn-secondary" data-mode="fan">💨 Fan</button>
                        <button class="button btn-secondary" data-mode="dry">💧 Dry</button>
                    </div>
                </div>

                <div class="control-section">
                    <label class="control-label">Fan Speed</label>
                    <div class="fan-buttons">
                        <button class="button btn-secondary" data-fan="low">Low</button>
                        <button class="button btn-secondary" data-fan="medium">Med</button>
                        <button class="button btn-secondary" data-fan="high">High</button>
                        <button class="button btn-secondary active" data-fan="auto">Auto</button>
                    </div>
                </div>

                <div class="control-section">
                    <label class="control-label">Features</label>
                    <div class="feature-buttons">
                        <button class="button btn-secondary" id="ecoBtn">🌱 Eco</button>
                        <button class="button btn-secondary" id="sleepBtn">😴 Sleep</button>
                        <button class="button btn-secondary" id="purifierBtn">💨 Purifier</button>
                    </div>
                </div>
            </div>

            <!-- Status Panel -->
            <div class="card">
                <h2>System Status</h2>
                
                <div class="temp-display">
                    <span id="currentTemp">22</span><span class="temp-unit">°C</span>
                </div>

                <div class="status-grid">
                    <div class="status-item">
                        <div class="status-item-label">Current Mode</div>
                        <div class="status-item-value" id="modeStatus">cool</div>
                    </div>
                    <div class="status-item">
                        <div class="status-item-label">Compressor</div>
                        <div class="status-item-value">
                            <span class="indicator inactive" id="compressorIndicator"></span>
                            <span id="compressorStatus">OFF</span>
                        </div>
                    </div>
                    <div class="status-item">
                        <div class="status-item-label">Humidity</div>
                        <div class="status-item-value" id="humidityStatus">45%</div>
                    </div>
                    <div class="status-item">
                        <div class="status-item-label">Fan Speed</div>
                        <div class="status-item-value" id="fanStatus">Auto</div>
                    </div>
                </div>

                <div class="energy-stats">
                    <div class="stat-card">
                        <div class="stat-value" id="powerConsumption">0W</div>
                        <div class="stat-label">Power Usage</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="energyUsed">0 kWh</div>
                        <div class="stat-label">Total Energy</div>
                    </div>
                </div>

                <div style="margin-top: 20px;">
                    <div class="status-item">
                        <div class="status-item-label">Air Quality</div>
                        <div class="status-item-value" id="airQuality">85</div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Charts and Logs -->
        <div class="main-grid">
            <div class="card">
                <h2>Temperature Trend</h2>
                <div class="chart-container">
                    <canvas id="tempChart"></canvas>
                </div>
            </div>

            <div class="card">
                <h2>Humidity Trend</h2>
                <div class="chart-container">
                    <canvas id="humidityChart"></canvas>
                </div>
            </div>
        </div>

        <!-- Operation Log -->
        <div class="card">
            <h2>Operation Log</h2>
            <div class="log-container" id="logContainer">
                <div class="log-entry">System initialized and ready</div>
            </div>
        </div>
    </div>

    <script>
        // System state
        let systemState = {
            power: false,
            mode: 'cool',
            fan: 'auto',
            targetTemp: 22,
            ambientTemp: 30
        };

        // Chart setup (using canvas for simplicity)
        const tempCanvas = document.getElementById('tempChart');
        const humidityCanvas = document.getElementById('humidityChart');
        const tempCtx = tempCanvas.getContext('2d');
        const humidityCtx = humidityCanvas.getContext('2d');

        // Initialize
        document.addEventListener('DOMContentLoaded', function() {
            setupEventListeners();
            updateStatus();
            setInterval(updateStatus, 1000);
        });

        function setupEventListeners() {
            // Power toggle
            document.getElementById('powerToggle').addEventListener('change', function() {
                systemState.power = this.checked;
                fetch('/api/power', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ power: this.checked })
                });
            });

            // Temperature slider
            document.getElementById('tempSlider').addEventListener('input', function() {
                systemState.targetTemp = parseInt(this.value);
                document.getElementById('tempValue').textContent = this.value + '°C';
                fetch('/api/temperature', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ temperature: this.value })
                });
            });

            // Ambient slider
            document.getElementById('ambientSlider').addEventListener('input', function() {
                systemState.ambientTemp = parseInt(this.value);
                document.getElementById('ambientValue').textContent = this.value + '°C';
                fetch('/api/ambient', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ ambient_temp: this.value })
                });
            });

            // Mode buttons
            document.querySelectorAll('[data-mode]').forEach(btn => {
                btn.addEventListener('click', function() {
                    const mode = this.dataset.mode;
                    systemState.mode = mode;
                    document.querySelectorAll('[data-mode]').forEach(b => b.classList.remove('active'));
                    this.classList.add('active');
                    fetch('/api/mode', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ mode: mode })
                    });
                });
            });

            // Fan buttons
            document.querySelectorAll('[data-fan]').forEach(btn => {
                btn.addEventListener('click', function() {
                    const fan = this.dataset.fan;
                    systemState.fan = fan;
                    document.querySelectorAll('[data-fan]').forEach(b => b.classList.remove('active'));
                    this.classList.add('active');
                    fetch('/api/fan', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ speed: fan })
                    });
                });
            });

            // Feature buttons
            document.getElementById('ecoBtn').addEventListener('click', function() {
                this.classList.toggle('active');
                fetch('/api/eco', { method: 'POST', headers: { 'Content-Type': 'application/json' } });
            });

            document.getElementById('sleepBtn').addEventListener('click', function() {
                this.classList.toggle('active');
                fetch('/api/sleep', { method: 'POST', headers: { 'Content-Type': 'application/json' } });
            });

            document.getElementById('purifierBtn').addEventListener('click', function() {
                this.classList.toggle('active');
                fetch('/api/purifier', { method: 'POST', headers: { 'Content-Type': 'application/json' } });
            });
        }

        async function updateStatus() {
            try {
                const response = await fetch('/api/status');
                const status = await response.json();

                // Update displays
                document.getElementById('currentTemp').textContent = status.current_temp.toFixed(1);
                document.getElementById('humidityStatus').textContent = status.current_humidity.toFixed(1) + '%';
                document.getElementById('modeStatus').textContent = status.ac_mode.toUpperCase();
                document.getElementById('fanStatus').textContent = status.fan_speed.toUpperCase();
                document.getElementById('powerConsumption').textContent = Math.round(status.energy_consumption) + 'W';
                document.getElementById('energyUsed').textContent = status.total_energy_used.toFixed(3) + ' kWh';
                document.getElementById('airQuality').textContent = status.air_quality;

                // Update compressor indicator
                const indicator = document.getElementById('compressorIndicator');
                const compressorStatus = document.getElementById('compressorStatus');
                if (status.compressor_running) {
                    indicator.classList.remove('inactive');
                    indicator.classList.add('active');
                    compressorStatus.textContent = 'RUNNING';
                } else {
                    indicator.classList.remove('active');
                    indicator.classList.add('inactive');
                    compressorStatus.textContent = 'OFF';
                }

                // Disable controls when power is off
                const controls = document.querySelectorAll('.slider, [data-mode], [data-fan], #ecoBtn, #sleepBtn, #purifierBtn');
                controls.forEach(ctrl => {
                    if (!status.power) {
                        ctrl.classList.add('disabled');
                    } else {
                        ctrl.classList.remove('disabled');
                    }
                });

                // Update charts
                drawChart(tempCanvas, tempCtx, status.temp_history, '#667eea');
                drawChart(humidityCanvas, humidityCtx, status.humidity_history, '#764ba2');

            } catch (error) {
                console.error('Error fetching status:', error);
            }
        }

        function drawChart(canvas, ctx, data, color) {
            if (!data || data.length === 0) return;

            const padding = 40;
            const width = canvas.width - 2 * padding;
            const height = canvas.height - 2 * padding;

            ctx.clearRect(0, 0, canvas.width, canvas.height);

            // Get min/max values
            const values = data.map(d => d.temp || d.humidity);
            const minVal = Math.min(...values);
            const maxVal = Math.max(...values);
            const range = maxVal - minVal || 1;

            // Draw axes
            ctx.strokeStyle = '#ddd';
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(padding, padding);
            ctx.lineTo(padding, canvas.height - padding);
            ctx.lineTo(canvas.width - padding, canvas.height - padding);
            ctx.stroke();

            // Draw grid lines
            ctx.strokeStyle = '#f0f0f0';
            for (let i = 0; i <= 5; i++) {
                const y = padding + (height / 5) * i;
                ctx.beginPath();
                ctx.moveTo(padding, y);
                ctx.lineTo(canvas.width - padding, y);
                ctx.stroke();
            }

            // Draw data line
            ctx.strokeStyle = color;
            ctx.lineWidth = 2;
            ctx.beginPath();

            data.forEach((point, index) => {
                const value = point.temp || point.humidity;
                const x = padding + (width / (data.length - 1 || 1)) * index;
                const y = canvas.height - padding - ((value - minVal) / range * height);

                if (index === 0) {
                    ctx.moveTo(x, y);
                } else {
                    ctx.lineTo(x, y);
                }
            });

            ctx.stroke();

            // Draw points
            ctx.fillStyle = color;
            data.forEach((point, index) => {
                const value = point.temp || point.humidity;
                const x = padding + (width / (data.length - 1 || 1)) * index;
                const y = canvas.height - padding - ((value - minVal) / range * height);

                ctx.beginPath();
                ctx.arc(x, y, 3, 0, 2 * Math.PI);
                ctx.fill();
            });

            // Draw labels
            ctx.fillStyle = '#999';
            ctx.font = '12px Arial';
            ctx.textAlign = 'center';
            ctx.fillText(minVal.toFixed(1), padding - 30, canvas.height - padding + 5);
            ctx.fillText(maxVal.toFixed(1), padding - 30, padding + 5);
        }

        // Resize canvas to fit container
        function resizeCanvases() {
            const containers = document.querySelectorAll('.chart-container');
            containers.forEach(container => {
                const canvas = container.querySelector('canvas');
                if (canvas) {
                    canvas.width = container.clientWidth - 30;
                    canvas.height = container.clientHeight;
                }
            });
        }

        resizeCanvases();
        window.addEventListener('resize', resizeCanvases);
    </script>
</body>
</html>
'''


if __name__ == '__main__':
    print("=" * 60)
    print("🌡️  Automated Climate Control System")
    print("=" * 60)
    print("\n✅ Starting Flask server...")
    print("📱 Open your browser and go to: http://localhost:5000")
    print("\n🔧 Features:")
    print("   • Real-time temperature and humidity monitoring")
    print("   • Multiple AC modes (Cool, Heat, Auto, Fan, Dry)")
    print("   • Adjustable fan speeds")
    print("   • Eco mode and Sleep mode")
    print("   • Air purifier control")
    print("   • Energy consumption tracking")
    print("   • Live temperature and humidity trends")
    print("   • Operation log")
    print("\n" + "=" * 60 + "\n")
    
    climate_control.start_simulation()
    app.run(debug=True, host='localhost', port=5000)
