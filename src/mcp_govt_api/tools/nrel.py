"""NREL (National Renewable Energy Laboratory) Alternative Fuel Data Center tools.

Provides access to EV charging stations and alternative fuel stations across the US.
API documentation: https://developer.nrel.gov/docs/transportation/alt-fuel-stations-v1/
"""

from mcp_govt_api.server import mcp
from mcp_govt_api.utils.http import fetch_json
from mcp_govt_api.utils.config import config


BASE_URL = "https://developer.nrel.gov/api/alt-fuel-stations/v1"

# Fuel type mapping for human-readable output
FUEL_TYPES = {
    "ELEC": "Electric",
    "LPG": "Propane (LPG)",
    "CNG": "Compressed Natural Gas (CNG)",
    "LNG": "Liquefied Natural Gas (LNG)",
    "BD": "Biodiesel",
    "E85": "Ethanol (E85)",
    "HY": "Hydrogen",
    "RD": "Renewable Diesel",
}

# EV connector types
CONNECTOR_TYPES = {
    "J1772": "J1772 (Level 2)",
    "CHADEMO": "CHAdeMO (DC Fast)",
    "J1772COMBO": "CCS (DC Fast)",
    "TESLA": "Tesla Supercharger",
    "NEMA515": "NEMA 5-15 (120V)",
    "NEMA520": "NEMA 5-20 (120V)",
    "NEMA1450": "NEMA 14-50 (240V)",
}


def _format_station(station: dict) -> str:
    """Format a single fuel station into a readable string."""
    name = station.get("station_name", "Unknown Station")
    address = f"{station.get('street_address', 'N/A')}, {station.get('city', 'N/A')}, {station.get('state', 'N/A')} {station.get('zip', '')}"
    
    fuel_type = station.get("fuel_type_code", "Unknown")
    fuel_name = FUEL_TYPES.get(fuel_type, fuel_type)
    
    lines = [
        f"**{name}**",
        f"Address: {address}",
        f"Fuel Type: {fuel_name}",
    ]
    
    # Add EV-specific details
    if fuel_type == "ELEC":
        ev_level = station.get("ev_level1_evse_num")
        ev_level2 = station.get("ev_level2_evse_num")
        ev_dc_fast = station.get("ev_dc_fast_num")
        
        connectors = []
        if station.get("ev_connector_types"):
            connectors = [CONNECTOR_TYPES.get(c, c) for c in station["ev_connector_types"]]
        
        ev_info = []
        if ev_level:
            ev_info.append(f"{ev_level} Level 1")
        if ev_level2:
            ev_info.append(f"{ev_level2} Level 2")
        if ev_dc_fast:
            ev_info.append(f"{ev_dc_fast} DC Fast")
        
        if ev_info:
            lines.append(f"EVSE Ports: {', '.join(ev_info)}")
        if connectors:
            lines.append(f"Connectors: {', '.join(connectors)}")
        
        # Network and pricing
        network = station.get("ev_network")
        if network:
            lines.append(f"Network: {network}")
        
        pricing = station.get("ev_pricing")
        if pricing:
            lines.append(f"Pricing: {pricing}")
    
    # Hours and phone
    hours = station.get("access_days_time")
    if hours:
        lines.append(f"Hours: {hours}")
    
    phone = station.get("station_phone")
    if phone:
        lines.append(f"Phone: {phone}")
    
    # Status
    status = station.get("status_code")
    if status == "E":
        lines.append("Status: Available")
    elif status == "P":
        lines.append("Status: Planned")
    elif status == "T":
        lines.append("Status: Temporarily Unavailable")
    
    # Distance if available
    distance = station.get("distance")
    if distance is not None:
        lines.append(f"Distance: {distance:.2f} miles")
    
    return "\n".join(lines)


@mcp.tool()
async def get_nearby_ev_chargers(
    latitude: float,
    longitude: float,
    radius_miles: int = 10,
    limit: int = 10,
) -> str:
    """Find EV charging stations near a location.

    Args:
        latitude: Latitude of the search center (e.g., 37.7749 for San Francisco)
        longitude: Longitude of the search center (e.g., -122.4194 for San Francisco)
        radius_miles: Search radius in miles (default: 10, max: 500)
        limit: Maximum number of stations to return (default: 10, max: 200)

    Returns:
        EV charging stations within the specified radius, including port types,
        connector types, network information, and pricing where available
    """
    # Validate and clamp parameters
    radius_miles = max(1, min(500, radius_miles))
    limit = max(1, min(200, limit))
    
    url = f"{BASE_URL}/nearest.json"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "radius": radius_miles,
        "fuel_type": "ELEC",
        "limit": limit,
        "status": "E",  # Only available stations
    }
    
    # Add API key if available
    if hasattr(config, 'nrel_api_key') and config.nrel_api_key:
        params["api_key"] = config.nrel_api_key
    
    data = await fetch_json(url, params=params)
    
    stations = data.get("fuel_stations", [])
    if not stations:
        return f"No EV charging stations found within {radius_miles} miles of ({latitude}, {longitude})"
    
    total_results = data.get("total_results", len(stations))
    
    result = [
        f"EV Charging Stations within {radius_miles} miles of ({latitude}, {longitude}) - {total_results} result(s):\n"
    ]
    
    for station in stations:
        result.append(_format_station(station))
    
    return "\n\n---\n\n".join(result)


@mcp.tool()
async def get_alternative_fuel_stations(
    latitude: float = None,
    longitude: float = None,
    city: str = None,
    state: str = None,
    zip_code: str = None,
    fuel_type: str = None,
    radius_miles: int = 10,
    limit: int = 10,
) -> str:
    """Find alternative fuel stations (EV, hydrogen, natural gas, biodiesel, etc.).

    Search by location (latitude/longitude OR city/state/zip) and optionally
    filter by fuel type.

    Args:
        latitude: Latitude for radius search (optional if using city/state/zip)
        longitude: Longitude for radius search (optional if using city/state/zip)
        city: City name (e.g., 'Austin') - use with state
        state: State code (e.g., 'TX') - use with city
        zip_code: ZIP code for location search
        fuel_type: Filter by fuel type - 'ELEC', 'HY', 'CNG', 'LNG', 'LPG', 'BD', 'E85', 'RD'
        radius_miles: Search radius in miles when using lat/lng (default: 10, max: 500)
        limit: Maximum number of stations to return (default: 10, max: 200)

    Returns:
        Alternative fuel stations matching the criteria, including fuel type,
        location details, and availability information
    """
    # Validate and clamp parameters
    radius_miles = max(1, min(500, radius_miles))
    limit = max(1, min(200, limit))
    
    # Validate fuel type
    valid_fuel_types = ["ELEC", "HY", "CNG", "LNG", "LPG", "BD", "E85", "RD"]
    if fuel_type and fuel_type.upper() not in valid_fuel_types:
        return f"Invalid fuel_type. Must be one of: {', '.join(valid_fuel_types)}"
    
    # Determine search method
    if latitude is not None and longitude is not None:
        url = f"{BASE_URL}/nearest.json"
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "radius": radius_miles,
            "limit": limit,
            "status": "E",
        }
    elif city and state:
        url = f"{BASE_URL}.json"
        params = {
            "city": city,
            "state": state.upper(),
            "limit": limit,
            "status": "E",
        }
    elif zip_code:
        url = f"{BASE_URL}.json"
        params = {
            "zip": zip_code,
            "limit": limit,
            "status": "E",
        }
    else:
        return "Please provide either: (1) latitude and longitude, (2) city and state, or (3) zip_code"
    
    # Add fuel type filter if specified
    if fuel_type:
        params["fuel_type"] = fuel_type.upper()
    
    # Add API key if available
    if hasattr(config, 'nrel_api_key') and config.nrel_api_key:
        params["api_key"] = config.nrel_api_key
    
    data = await fetch_json(url, params=params)
    
    stations = data.get("fuel_stations", [])
    if not stations:
        location_desc = []
        if latitude and longitude:
            location_desc.append(f"({latitude}, {longitude})")
        if city:
            location_desc.append(f"{city}, {state}")
        if zip_code:
            location_desc.append(f"ZIP {zip_code}")
        
        fuel_desc = f" with fuel type {fuel_type}" if fuel_type else ""
        return f"No alternative fuel stations found near {', '.join(location_desc)}{fuel_desc}"
    
    total_results = data.get("total_results", len(stations))
    
    # Build header
    location_str = []
    if latitude and longitude:
        location_str.append(f"({latitude}, {longitude})")
    if city:
        location_str.append(f"{city}, {state}")
    if zip_code:
        location_str.append(f"ZIP {zip_code}")
    
    fuel_header = f" - {FUEL_TYPES.get(fuel_type.upper(), fuel_type)}" if fuel_type else ""
    result = [
        f"Alternative Fuel Stations near {', '.join(location_str)}{fuel_header} - {total_results} result(s):\n"
    ]
    
    for station in stations:
        result.append(_format_station(station))
    
    return "\n\n---\n\n".join(result)


@mcp.tool()
async def get_clean_energy_site_summary(
    latitude: float,
    longitude: float,
    radius_miles: int = 25,
) -> str:
    """Get a summary of clean energy infrastructure near a location.

    Provides an overview of EV charging, hydrogen, natural gas, and other
    alternative fuel stations in the area, grouped by fuel type.

    Args:
        latitude: Latitude of the search center
        longitude: Longitude of the search center
        radius_miles: Search radius in miles (default: 25, max: 500)

    Returns:
        A summary of clean energy infrastructure including counts by fuel type
        and key station details
    """
    radius_miles = max(1, min(500, radius_miles))
    
    url = f"{BASE_URL}/nearest.json"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "radius": radius_miles,
        "limit": 200,  # Get max to analyze
        "status": "E",
    }
    
    # Add API key if available
    if hasattr(config, 'nrel_api_key') and config.nrel_api_key:
        params["api_key"] = config.nrel_api_key
    
    data = await fetch_json(url, params=params)
    
    stations = data.get("fuel_stations", [])
    if not stations:
        return f"No clean energy stations found within {radius_miles} miles of ({latitude}, {longitude})"
    
    # Group by fuel type
    by_fuel_type = {}
    ev_networks = {}
    total_ev_ports = {"level1": 0, "level2": 0, "dc_fast": 0}
    
    for station in stations:
        fuel_type = station.get("fuel_type_code", "Unknown")
        
        if fuel_type not in by_fuel_type:
            by_fuel_type[fuel_type] = []
        by_fuel_type[fuel_type].append(station)
        
        # Count EV details
        if fuel_type == "ELEC":
            network = station.get("ev_network", "Other")
            ev_networks[network] = ev_networks.get(network, 0) + 1
            
            total_ev_ports["level1"] += station.get("ev_level1_evse_num", 0) or 0
            total_ev_ports["level2"] += station.get("ev_level2_evse_num", 0) or 0
            total_ev_ports["dc_fast"] += station.get("ev_dc_fast_num", 0) or 0
    
    # Build summary
    result = [
        f"# Clean Energy Infrastructure Summary",
        f"Location: ({latitude}, {longitude}) within {radius_miles} miles\n",
        f"**Total Stations: {len(stations)}**\n",
        "## By Fuel Type",
    ]
    
    for fuel_code, fuel_name in FUEL_TYPES.items():
        if fuel_code in by_fuel_type:
            count = len(by_fuel_type[fuel_code])
            result.append(f"- **{fuel_name}**: {count} station(s)")
    
    # EV-specific breakdown
    if "ELEC" in by_fuel_type:
        ev_stations = by_fuel_type["ELEC"]
        result.extend([
            "\n## EV Charging Details",
            f"**Total EV Stations**: {len(ev_stations)}",
            f"**Total Ports**: {sum(total_ev_ports.values())}",
            f"  - Level 1: {total_ev_ports['level1']}",
            f"  - Level 2: {total_ev_ports['level2']}",
            f"  - DC Fast: {total_ev_ports['dc_fast']}",
            "\n### Networks",
        ])
        
        for network, count in sorted(ev_networks.items(), key=lambda x: -x[1]):
            result.append(f"- {network}: {count} station(s)")
        
        # Show top EV stations
        result.extend(["\n## Top EV Charging Stations"])
        for station in ev_stations[:5]:
            result.append(_format_station(station))
    
    # Show sample of other fuel types
    other_fuels = [ft for ft in by_fuel_type.keys() if ft != "ELEC"]
    if other_fuels:
        result.extend(["\n## Other Alternative Fuel Stations"])
        for fuel_type in other_fuels[:3]:  # Limit to first 3 types
            stations_of_type = by_fuel_type[fuel_type][:2]  # Max 2 per type
            for station in stations_of_type:
                result.append(_format_station(station))
    
    return "\n\n---\n\n".join(result)
