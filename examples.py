"""
Example usage of MCP Civic Data.

This script demonstrates how to use the MCP Civic Data server
programmatically or as a reference for Claude/AI integrations.
"""

import asyncio
import json

# Example: Weather data query
async def get_weather_example():
    """Example: Get weather forecast for a location."""
    # This would be called through the MCP server
    # For standalone usage, you can use the underlying functions
    
    print("Example 1: Weather Forecast")
    print("-" * 40)
    print("Query: What's the weather in Washington DC?")
    print("Tool: get_noaa_forecast")
    print("Parameters: {'latitude': 38.9072, 'longitude': -77.0369}")
    print()

# Example: Earthquake data
async def get_earthquake_example():
    """Example: Get recent earthquake data."""
    print("Example 2: Earthquake Data")
    print("-" * 40)
    print("Query: Any recent earthquakes near San Francisco?")
    print("Tool: get_recent_earthquakes")
    print("Parameters: {'min_magnitude': 2.5, 'days': 7}")
    print()

# Example: Air quality
async def get_air_quality_example():
    """Example: Get air quality data."""
    print("Example 3: Air Quality")
    print("-" * 40)
    print("Query: What's the air quality in Beijing?")
    print("Tool: get_openaq_latest")
    print("Parameters: {'city': 'Beijing', 'parameter': 'pm25'}")
    print()

# Example: Economic data
async def get_economics_example():
    """Example: Get economic indicators."""
    print("Example 4: Economic Data")
    print("-" * 40)
    print("Query: Compare GDP between USA, China, and India")
    print("Tool: get_world_bank_indicator")
    print("Parameters: {'indicator': 'NY.GDP.MKTP.CD', 'countries': ['US', 'CN', 'IN']}")
    print()

async def main():
    """Run all examples."""
    print("\n" + "=" * 50)
    print("MCP CIVIC DATA - USAGE EXAMPLES")
    print("=" * 50 + "\n")
    
    await get_weather_example()
    await get_earthquake_example()
    await get_air_quality_example()
    await get_economics_example()
    
    print("=" * 50)
    print("For more examples, see the README.md")
    print("=" * 50 + "\n")

if __name__ == "__main__":
    asyncio.run(main())
