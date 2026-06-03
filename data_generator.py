"""
Synthetic Home Data Generator
Generates realistic smart home data for demo purposes.
Supports 3 profiles: family, single, elderly.
"""

import random
import math
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field


@dataclass
class HouseProfile:
    name: str
    description: str
    base_watts: int
    peak_multiplier: float
    motion_frequency: float  # events per hour
    hvac_setpoint: int
    rooms: List[str]
    devices: List[Dict[str, Any]]


PROFILES = {
    "family": HouseProfile(
        name="The Wilson Family",
        description="4-bed suburban home, 2 kids, 1 EV",
        base_watts=400,
        peak_multiplier=3.5,
        motion_frequency=8.0,
        hvac_setpoint=21,
        rooms=["living_room", "kitchen", "bedroom_master", "bedroom_kids", "garage", "garden"],
        devices=[
            {"id": "light_living", "name": "Living Room Light", "type": "light", "room": "living_room", "watts": 60, "state": "on"},
            {"id": "light_kitchen", "name": "Kitchen Light", "type": "light", "room": "kitchen", "watts": 40, "state": "on"},
            {"id": "light_master", "name": "Master Bedroom Light", "type": "light", "room": "bedroom_master", "watts": 40, "state": "off"},
            {"id": "light_kids", "name": "Kids Bedroom Light", "type": "light", "room": "bedroom_kids", "watts": 40, "state": "off"},
            {"id": "kettle", "name": "Electric Kettle", "type": "switch", "room": "kitchen", "watts": 2000, "state": "off"},
            {"id": "dishwasher", "name": "Dishwasher", "type": "switch", "room": "kitchen", "watts": 1800, "state": "off"},
            {"id": "hvac", "name": "HVAC System", "type": "hvac", "room": "living_room", "watts": 1500, "state": "on", "setpoint": 21},
            {"id": "ev_charger", "name": "EV Charger", "type": "switch", "room": "garage", "watts": 7200, "state": "off"},
            {"id": "tv", "name": "Smart TV", "type": "switch", "room": "living_room", "watts": 120, "state": "on"},
            {"id": "fridge", "name": "Refrigerator", "type": "sensor", "room": "kitchen", "watts": 150, "state": "active"},
            {"id": "washing_machine", "name": "Washing Machine", "type": "switch", "room": "kitchen", "watts": 2200, "state": "off"},
            {"id": "front_door", "name": "Front Door Lock", "type": "lock", "room": "living_room", "watts": 5, "state": "locked"},
        ]
    ),
    "single": HouseProfile(
        name="Alex - City Apartment",
        description="1-bed apartment, remote worker, no car",
        base_watts=250,
        peak_multiplier=2.2,
        motion_frequency=4.0,
        hvac_setpoint=20,
        rooms=["living_room", "bedroom", "kitchen", "bathroom"],
        devices=[
            {"id": "light_living", "name": "Living Room Light", "type": "light", "room": "living_room", "watts": 40, "state": "on"},
            {"id": "light_bedroom", "name": "Bedroom Light", "type": "light", "room": "bedroom", "watts": 30, "state": "off"},
            {"id": "light_kitchen", "name": "Kitchen Light", "type": "light", "room": "kitchen", "watts": 35, "state": "on"},
            {"id": "kettle", "name": "Electric Kettle", "type": "switch", "room": "kitchen", "watts": 2000, "state": "off"},
            {"id": "ac", "name": "Air Conditioner", "type": "hvac", "room": "living_room", "watts": 1200, "state": "on", "setpoint": 20},
            {"id": "computer", "name": "Workstation", "type": "switch", "room": "living_room", "watts": 300, "state": "on"},
            {"id": "tv", "name": "Smart TV", "type": "switch", "room": "living_room", "watts": 100, "state": "off"},
            {"id": "fridge", "name": "Refrigerator", "type": "sensor", "room": "kitchen", "watts": 120, "state": "active"},
            {"id": "coffee_machine", "name": "Coffee Machine", "type": "switch", "room": "kitchen", "watts": 800, "state": "off"},
        ]
    ),
    "elderly": HouseProfile(
        name="Margaret - Retirement Home",
        description="2-bed bungalow, medical alert system",
        base_watts=350,
        peak_multiplier=2.0,
        motion_frequency=3.0,
        hvac_setpoint=22,
        rooms=["living_room", "bedroom", "kitchen", "bathroom", "hallway"],
        devices=[
            {"id": "light_living", "name": "Living Room Light", "type": "light", "room": "living_room", "watts": 50, "state": "on"},
            {"id": "light_bedroom", "name": "Bedroom Light", "type": "light", "room": "bedroom", "watts": 40, "state": "off"},
            {"id": "light_hallway", "name": "Hallway Light", "type": "light", "room": "hallway", "watts": 30, "state": "on"},
            {"id": "kettle", "name": "Electric Kettle", "type": "switch", "room": "kitchen", "watts": 2000, "state": "off"},
            {"id": "heating", "name": "Central Heating", "type": "hvac", "room": "living_room", "watts": 2000, "state": "on", "setpoint": 22},
            {"id": "medical_alert", "name": "Medical Alert Hub", "type": "sensor", "room": "bedroom", "watts": 10, "state": "active"},
            {"id": "tv", "name": "Smart TV", "type": "switch", "room": "living_room", "watts": 80, "state": "on"},
            {"id": "fridge", "name": "Refrigerator", "type": "sensor", "room": "kitchen", "watts": 130, "state": "active"},
            {"id": "microwave", "name": "Microwave", "type": "switch", "room": "kitchen", "watts": 1000, "state": "off"},
            {"id": "front_door", "name": "Front Door Sensor", "type": "sensor", "room": "hallway", "watts": 2, "state": "closed"},
        ]
    ),
}


class SyntheticHome:
    def __init__(self, profile_key: str = "family", speed_multiplier: float = 60.0):
        """
        speed_multiplier: 1 real second = X simulated seconds
        60x = 1 real minute = 1 simulated hour
        """
        self.profile = PROFILES[profile_key]
        self.speed = speed_multiplier
        self.started_at = datetime.now()
        self.simulated_time = datetime.now().replace(hour=7, minute=0, second=0, microsecond=0)
        self.last_update = time.time()
        
        # Mutable state
        self.device_states = {d["id"]: dict(d) for d in self.profile.devices}
        self.sensor_history = []
        self.energy_readings = []
        self.brain_synapses = []
        self.safety_violations = []
        self.autonomous_actions_today = 0
        
        # Generate initial synapses
        self._init_synapses()
        
    def _init_synapses(self):
        """Create realistic learned synapses"""
        synapse_templates = [
            ("sensors/motion/living_room", "devices/light/living_room", 0.78),
            ("sensors/motion/kitchen", "devices/switch/kettle", 0.65),
            ("sensors/temperature/bedroom", "devices/hvac", 0.52),
            ("sensors/door/front", "devices/light/hallway", 0.71),
            ("sensors/time/morning", "devices/switch/kettle", 0.83),
            ("sensors/time/evening", "devices/light/living_room", 0.69),
        ]
        for i, (pre, post, weight) in enumerate(synapse_templates):
            self.brain_synapses.append({
                "id": i + 1,
                "pre_topic": pre,
                "post_topic": post,
                "weight": weight,
                "spike_count": int(weight * 100),
                "status": "AUTONOMOUS" if weight > 0.7 else "LEARNING"
            })
    
    def _advance_time(self):
        """Advance simulated clock based on real elapsed time"""
        now = time.time()
        elapsed_real = now - self.last_update
        self.last_update = now
        
        # Advance simulated time
        simulated_delta = timedelta(seconds=elapsed_real * self.speed)
        self.simulated_time += simulated_delta
        
        # Wrap around day
        if self.simulated_time.hour >= 23 and self.simulated_time.minute >= 59:
            self.simulated_time = self.simulated_time.replace(hour=0, minute=0)
            self.autonomous_actions_today = 0
    
    def _get_time_factor(self) -> float:
        """Returns 0.0-1.0 representing activity level based on hour"""
        hour = self.simulated_time.hour + self.simulated_time.minute / 60.0
        
        # Morning peak: 7-9am
        if 7 <= hour < 9:
            return 0.8 + 0.2 * math.sin((hour - 7) * math.pi / 2)
        # Day baseline: 9am-5pm
        elif 9 <= hour < 17:
            return 0.3 + 0.1 * math.sin((hour - 9) * math.pi / 8)
        # Evening peak: 5-9pm
        elif 17 <= hour < 21:
            return 0.7 + 0.3 * math.sin((hour - 17) * math.pi / 4)
        # Night: 9pm-7am
        else:
            return 0.15 + 0.05 * random.random()
    
    def _generate_energy(self) -> Dict[str, Any]:
        """Generate current energy state"""
        self._advance_time()
        time_factor = self._get_time_factor()
        
        # Base load + time-based variation + noise
        current_watts = self.profile.base_watts * (0.5 + time_factor * self.profile.peak_multiplier)
        current_watts += random.gauss(0, current_watts * 0.05)  # 5% noise
        current_watts = max(100, current_watts)
        
        # Calculate daily cost (approx 30p/kWh peak, 15p off-peak)
        hour = self.simulated_time.hour
        is_peak = 17 <= hour < 21
        price_per_kwh = 0.30 if is_peak else 0.15
        
        # Today cost so far
        today_kwh = (current_watts / 1000) * (hour + self.simulated_time.minute / 60) * 0.8
        today_cost = today_kwh * price_per_kwh
        
        # Optimized cost (what NestShift saved)
        baseline_cost = today_kwh * 0.30  # Without optimization
        savings = baseline_cost - today_cost
        
        # Generate 24h history
        if len(self.energy_readings) == 0 or random.random() < 0.1:
            self.energy_readings = []
            for h in range(24):
                h_factor = self._get_time_factor_for_hour(h)
                watts = self.profile.base_watts * (0.5 + h_factor * self.profile.peak_multiplier)
                self.energy_readings.append({
                    "hour": h,
                    "usage": round(watts, 1),
                    "cost": round((watts / 1000) * 0.25, 3)
                })
        
        return {
            "currentUsage": round(current_watts, 1),
            "todayCost": round(today_cost, 2),
            "weekCost": round(today_cost * 5.2, 2),
            "monthCost": round(today_cost * 22, 2),
            "tariff": "agile" if not is_peak else "peak",
            "usageHistory": self.energy_readings,
            "savingsToday": round(savings, 2),
        }
    
    def _get_time_factor_for_hour(self, hour: int) -> float:
        if 7 <= hour < 9:
            return 0.9
        elif 9 <= hour < 17:
            return 0.35
        elif 17 <= hour < 21:
            return 0.85
        else:
            return 0.2
    
    def _generate_sensors(self) -> Dict[str, Any]:
        """Generate sensor readings"""
        hour = self.simulated_time.hour
        time_factor = self._get_time_factor()
        
        # Temperature varies by time and HVAC setpoint
        base_temp = 18 + time_factor * 3
        if self.profile.hvac_setpoint > 20:
            base_temp += 1.5
        
        sensors = {
            "nestshift/sensors/motion/living_room": {
                "state": random.random() < time_factor * 0.6,
                "last_change": int(time.time() - random.randint(60, 3600))
            },
            "nestshift/sensors/motion/kitchen": {
                "state": random.random() < time_factor * 0.4,
                "last_change": int(time.time() - random.randint(60, 1800))
            },
            "nestshift/sensors/temperature/living_room": {
                "value": round(base_temp + random.gauss(0, 0.5), 1),
                "unit": "C",
                "last_change": int(time.time() - 300)
            },
            "nestshift/sensors/temperature/bedroom": {
                "value": round(base_temp - 1.5 + random.gauss(0, 0.3), 1),
                "unit": "C",
                "last_change": int(time.time() - 300)
            },
            "nestshift/sensors/door/front": {
                "state": "closed" if random.random() > 0.1 else "open",
                "last_change": int(time.time() - random.randint(300, 7200))
            },
            "nestshift/sensors/power/aggregate": {
                "watts": round(self._generate_energy()["currentUsage"], 1),
                "last_change": int(time.time())
            },
        }
        return sensors
    
    def _generate_brain(self) -> Dict[str, Any]:
        """Generate NARE brain status"""
        time_factor = self._get_time_factor()
        
        # Occasionally increment autonomous actions
        if random.random() < 0.05:
            self.autonomous_actions_today += 1
        
        return {
            "neuronsActive": len(self.profile.rooms) * 4 + int(time_factor * 10),
            "synapsesTotal": len(self.brain_synapses),
            "spikesLastHour": int(time_factor * 2000 + random.gauss(0, 200)),
            "avgLatency": round(2.0 + random.gauss(0, 0.5), 1),
            "autonomousActions": self.autonomous_actions_today,
            "manualOverrides": random.randint(0, 5),
            "intentDistribution": [
                {"topic": "light/living_room", "weight": 0.72, "spikes": 234},
                {"topic": "light/bedroom", "weight": 0.58, "spikes": 189},
                {"topic": "hvac", "weight": 0.45, "spikes": 156},
                {"topic": "lock/front", "weight": 0.38, "spikes": 98}
            ]
        }
    
    def _generate_safety(self) -> Dict[str, Any]:
        """Generate safety monitor state"""
        energy = self._generate_energy()
        high_power = sum(1 for d in self.device_states.values() if d.get("state") in ["on", "active"] and d.get("watts", 0) > 1000)
        
        return {
            "hvacSetpoint": self.profile.hvac_setpoint,
            "highPowerDevices": high_power,
            "maxHighPower": 3,
            "sensorAnomalies": [],
            "inhibitoryDevices": ["oven", "stove"],
            "status": "clear",
            "violations": [
                {"id": 1, "time": "2026-05-25T18:32:15", "action": "hvac:set_temperature(35)", "reason": "hvac_max_temp_c", "blocked": True},
                {"id": 2, "time": "2026-05-25T14:15:42", "action": "oven:turn_on()", "reason": "max_device_watts", "blocked": True},
            ]
        }
    
    def get_overview(self) -> Dict[str, Any]:
        energy = self._generate_energy()
        active_devices = sum(1 for d in self.device_states.values() if d.get("state") in ["on", "active"])
        
        return {
            "systemStatus": "operational",
            "uptime": 86400 + int((datetime.now() - self.started_at).total_seconds()),
            "cpuUsage": int(15 + self._get_time_factor() * 20 + random.gauss(0, 3)),
            "memoryUsage": 412 + int(random.gauss(0, 20)),
            "activeDevices": active_devices,
            "totalDevices": len(self.device_states),
            "mqttMessagesPerMin": int(40 + self._get_time_factor() * 30 + random.gauss(0, 5))
        }
    
    def get_all_data(self) -> Dict[str, Any]:
        """Get complete dashboard dataset"""
        return {
            "overview": self.get_overview(),
            "brain": self._generate_brain(),
            "energy": self._generate_energy(),
            "devices": {
                "total": len(self.device_states),
                "online": sum(1 for d in self.device_states.values() if d.get("state") in ["on", "active", "locked"]),
                "offline": sum(1 for d in self.device_states.values() if d.get("state") in ["off", "inactive"]),
                "deviceList": list(self.device_states.values())
            },
            "safety": self._generate_safety(),
            "sensors": self._generate_sensors(),
            "simulatedTime": self.simulated_time.isoformat(),
        }
