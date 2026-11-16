"""Domain enumerations and system-wide default constants for RouteIQ."""

from enum import Enum
from typing import Dict, List, Tuple


class TransportMode(str, Enum):
    """Supported transportation modes."""

    WALKING = "Walking"
    E_SHUTTLE = "E-Shuttle"
    AUTO_RICKSHAW = "Auto_Rickshaw"
    PUBLIC_BUS = "Public_Bus"
    METRO_TRAIN = "Metro_Train"
    PREMIUM_CAB = "Premium_Cab"
    DRIVING = "Driving"
    TWO_WHEELER = "Two_Wheeler"
    BICYCLE = "Bicycle"

    @classmethod
    def from_string(cls, value: str) -> "TransportMode":
        """Match string case-insensitively or return a clean fallback."""
        clean = value.strip().replace(" ", "_")
        for mode in cls:
            if mode.value.lower() == clean.lower() or mode.name.lower() == clean.lower():
                return mode
        return cls.WALKING


class OptimizationPriority(str, Enum):
    """User priority preferences for routing."""

    FASTEST = "Fastest"
    CHEAPEST = "Cheapest"
    ECO_FRIENDLY = "Eco-Friendly"
    BALANCED = "Balanced"


class RouteProviderType(str, Enum):
    """Origin of route calculation."""

    LIVE_GOOGLE = "Live Google Maps"
    OFFLINE_DEMO = "Offline Hub Graph"


class CongestionLevel(str, Enum):
    """Qualitative road traffic congestion levels."""

    LIGHT = "Light Traffic"
    MODERATE = "Moderate Traffic"
    HEAVY = "Heavy Rush Hour Traffic"
    SEVERE = "Severe Traffic Gridlock"


# Default operational constants
DEFAULT_RUSH_HOURS: List[Tuple[int, int]] = [(8, 10), (17, 19)]
DEFAULT_CONGESTION_MULTIPLIER: float = 1.5
DEFAULT_ROAD_VEHICLES: List[str] = [
    "Auto_Rickshaw",
    "Premium_Cab",
    "Public_Bus",
    "Driving",
    "Two_Wheeler",
]

DEFAULT_SPEED_KMH: Dict[str, float] = {
    "Walking": 4.5,
    "Bicycle": 15.0,
    "E-Shuttle": 20.0,
    "Auto_Rickshaw": 25.0,
    "Public_Bus": 20.0,
    "Metro_Train": 40.0,
    "Premium_Cab": 35.0,
    "Driving": 35.0,
    "Two_Wheeler": 30.0,
}

# Estimated Carbon Emissions per passenger-km (kg CO2 / km)
DEFAULT_EMISSION_FACTORS: Dict[str, float] = {
    "Walking": 0.0,
    "Bicycle": 0.0,
    "E-Shuttle": 0.02,
    "Metro_Train": 0.015,
    "Public_Bus": 0.045,
    "Two_Wheeler": 0.07,
    "Auto_Rickshaw": 0.08,
    "Premium_Cab": 0.17,
    "Driving": 0.16,
}

# Estimated Fare Rates: (Base Fare INR, Per-Km Fare INR)
DEFAULT_FARE_RATES: Dict[str, Tuple[float, float]] = {
    "Walking": (0.0, 0.0),
    "Bicycle": (0.0, 0.0),
    "E-Shuttle": (10.0, 2.0),
    "Metro_Train": (10.0, 3.0),
    "Public_Bus": (5.0, 2.5),
    "Two_Wheeler": (15.0, 6.0),
    "Auto_Rickshaw": (25.0, 15.0),
    "Premium_Cab": (50.0, 22.0),
    "Driving": (30.0, 12.0),
}

# Known coordinates for offline demo hubs
DEFAULT_HUB_COORDINATES: Dict[str, Tuple[float, float]] = {
    "hostel_block": (28.5450, 77.1925),
    "campus_gate": (28.5465, 77.1950),
    "tech_park_metro": (28.5520, 77.2050),
    "city_center": (28.6304, 77.2177),
    "connaught place": (28.6315, 77.2167),
    "cyber hub": (28.4986, 77.0898),
    "india gate": (28.6129, 77.2295),
    "aerocity": (28.5505, 77.1215),
}
