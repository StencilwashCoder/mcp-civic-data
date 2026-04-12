"""Tests for NREL tools."""

import pytest
import respx
from httpx import Response

from mcp_govt_api.tools.nrel import (
    get_nearby_ev_chargers,
    get_alternative_fuel_stations,
    get_clean_energy_site_summary,
)


@pytest.mark.asyncio
@respx.mock
async def test_get_nearby_ev_chargers_success():
    """Test successful EV charger search."""
    mock_data = {
        "fuel_stations": [
            {
                "station_name": "Test EV Station",
                "street_address": "123 Main St",
                "city": "Austin",
                "state": "TX",
                "zip": "78701",
                "fuel_type_code": "ELEC",
                "ev_level2_evse_num": 4,
                "ev_connector_types": ["J1772", "CHADEMO"],
                "distance": 2.5,
                "status_code": "E",
            }
        ],
        "total_results": 1,
    }
    
    route = respx.get("https://developer.nrel.gov/api/alt-fuel-stations/v1/nearest.json").mock(
        return_value=Response(200, json=mock_data)
    )
    
    result = await get_nearby_ev_chargers(
        latitude=30.2672,
        longitude=-97.7431,
        radius_miles=10,
        limit=5,
    )
    
    assert "Test EV Station" in result
    assert "123 Main St" in result
    assert "Austin, TX" in result
    assert "2.50 miles" in result
    assert "4 Level 2" in result
    assert route.called


@pytest.mark.asyncio
@respx.mock
async def test_get_nearby_ev_chargers_empty():
    """Test EV charger search with no results."""
    mock_data = {"fuel_stations": [], "total_results": 0}
    
    route = respx.get("https://developer.nrel.gov/api/alt-fuel-stations/v1/nearest.json").mock(
        return_value=Response(200, json=mock_data)
    )
    
    result = await get_nearby_ev_chargers(
        latitude=30.2672,
        longitude=-97.7431,
        radius_miles=10,
    )
    
    assert "No EV charging stations found" in result
    assert route.called


@pytest.mark.asyncio
@respx.mock
async def test_get_alternative_fuel_stations_by_lat_lng():
    """Test alternative fuel search by lat/lng."""
    mock_data = {
        "fuel_stations": [
            {
                "station_name": "Hydrogen Station",
                "street_address": "456 Oak Ave",
                "city": "Los Angeles",
                "state": "CA",
                "zip": "90001",
                "fuel_type_code": "HY",
                "distance": 5.0,
                "status_code": "E",
            }
        ],
        "total_results": 1,
    }
    
    route = respx.get("https://developer.nrel.gov/api/alt-fuel-stations/v1/nearest.json").mock(
        return_value=Response(200, json=mock_data)
    )
    
    result = await get_alternative_fuel_stations(
        latitude=34.0522,
        longitude=-118.2437,
        fuel_type="HY",
        radius_miles=25,
    )
    
    assert "Hydrogen Station" in result
    assert "Hydrogen" in result
    assert "456 Oak Ave" in result
    assert route.called


@pytest.mark.asyncio
@respx.mock
async def test_get_alternative_fuel_stations_by_city():
    """Test alternative fuel search by city/state."""
    mock_data = {
        "fuel_stations": [
            {
                "station_name": "CNG Station",
                "street_address": "789 Pine St",
                "city": "Denver",
                "state": "CO",
                "zip": "80202",
                "fuel_type_code": "CNG",
                "status_code": "E",
            }
        ],
        "total_results": 1,
    }
    
    route = respx.get("https://developer.nrel.gov/api/alt-fuel-stations/v1.json").mock(
        return_value=Response(200, json=mock_data)
    )
    
    result = await get_alternative_fuel_stations(
        city="Denver",
        state="CO",
        fuel_type="CNG",
    )
    
    assert "CNG Station" in result
    assert "Compressed Natural Gas (CNG)" in result
    assert route.called


@pytest.mark.asyncio
@respx.mock
async def test_get_alternative_fuel_stations_invalid_fuel_type():
    """Test validation of invalid fuel type."""
    result = await get_alternative_fuel_stations(
        city="Denver",
        state="CO",
        fuel_type="INVALID",
    )
    
    assert "Invalid fuel_type" in result


@pytest.mark.asyncio
@respx.mock
async def test_get_alternative_fuel_stations_no_location():
    """Test error when no location provided."""
    result = await get_alternative_fuel_stations()
    
    assert "Please provide either" in result


@pytest.mark.asyncio
@respx.mock
async def test_get_clean_energy_site_summary():
    """Test clean energy site summary."""
    mock_data = {
        "fuel_stations": [
            {
                "station_name": "EV Station 1",
                "street_address": "111 Main St",
                "city": "Austin",
                "state": "TX",
                "fuel_type_code": "ELEC",
                "ev_level2_evse_num": 4,
                "ev_dc_fast_num": 2,
                "ev_connector_types": ["J1772", "CHADEMO"],
                "ev_network": "ChargePoint",
                "distance": 2.0,
                "status_code": "E",
            },
            {
                "station_name": "Hydrogen Station",
                "street_address": "222 Oak Ave",
                "city": "Austin",
                "state": "TX",
                "fuel_type_code": "HY",
                "distance": 8.0,
                "status_code": "E",
            },
        ],
        "total_results": 2,
    }
    
    route = respx.get("https://developer.nrel.gov/api/alt-fuel-stations/v1/nearest.json").mock(
        return_value=Response(200, json=mock_data)
    )
    
    result = await get_clean_energy_site_summary(
        latitude=30.2672,
        longitude=-97.7431,
        radius_miles=25,
    )
    
    assert "Clean Energy Infrastructure Summary" in result
    assert "Electric: 1 station(s)" in result
    assert "Hydrogen: 1 station(s)" in result
    assert "EV Charging Details" in result
    assert "ChargePoint" in result
    assert "6" in result  # Total EV ports (4 L2 + 2 DC Fast)
    assert route.called


@pytest.mark.asyncio
@respx.mock
async def test_get_clean_energy_site_summary_empty():
    """Test clean energy summary with no results."""
    mock_data = {"fuel_stations": [], "total_results": 0}
    
    route = respx.get("https://developer.nrel.gov/api/alt-fuel-stations/v1/nearest.json").mock(
        return_value=Response(200, json=mock_data)
    )
    
    result = await get_clean_energy_site_summary(
        latitude=30.2672,
        longitude=-97.7431,
    )
    
    assert "No clean energy stations found" in result
    assert route.called
