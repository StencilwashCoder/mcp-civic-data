"""BEA (Bureau of Economic Analysis) regional and national economic accounts tools.

Provides access to GDP, personal income, and employment data from the US BEA API.
API Key required: Register at https://apps.bea.gov/API/signup/index.cfm
"""

from mcp_govt_api.server import mcp
from mcp_govt_api.utils.http import fetch_json
from mcp_govt_api.utils.config import config


BEA_BASE = "https://apps.bea.gov/api/data"

# BEA Dataset names
GDP_DATASET = "NIPA"  # National Income and Product Accounts
REGIONAL_DATASET = "Regional"

# State FIPS to name mapping
STATE_FIPS = {
    "01": "Alabama", "02": "Alaska", "04": "Arizona", "05": "Arkansas",
    "06": "California", "08": "Colorado", "09": "Connecticut", "10": "Delaware",
    "11": "District of Columbia", "12": "Florida", "13": "Georgia", "15": "Hawaii",
    "16": "Idaho", "17": "Illinois", "18": "Indiana", "19": "Iowa",
    "20": "Kansas", "21": "Kentucky", "22": "Louisiana", "23": "Maine",
    "24": "Maryland", "25": "Massachusetts", "26": "Michigan", "27": "Minnesota",
    "28": "Mississippi", "29": "Missouri", "30": "Montana", "31": "Nebraska",
    "32": "Nevada", "33": "New Hampshire", "34": "New Jersey", "35": "New Mexico",
    "36": "New York", "37": "North Carolina", "38": "North Dakota", "39": "Ohio",
    "40": "Oklahoma", "41": "Oregon", "42": "Pennsylvania", "44": "Rhode Island",
    "45": "South Carolina", "46": "South Dakota", "47": "Tennessee", "48": "Texas",
    "49": "Utah", "50": "Vermont", "51": "Virginia", "53": "Washington",
    "54": "West Virginia", "55": "Wisconsin", "56": "Wyoming"
}

# State name to FIPS mapping
STATE_NAME_TO_FIPS = {v.upper(): k for k, v in STATE_FIPS.items()}
STATE_ABBREV_TO_FIPS = {
    "AL": "01", "AK": "02", "AZ": "04", "AR": "05", "CA": "06",
    "CO": "08", "CT": "09", "DE": "10", "DC": "11", "FL": "12",
    "GA": "13", "HI": "15", "ID": "16", "IL": "17", "IN": "18",
    "IA": "19", "KS": "20", "KY": "21", "LA": "22", "ME": "23",
    "MD": "24", "MA": "25", "MI": "26", "MN": "27", "MS": "28",
    "MO": "29", "MT": "30", "NE": "31", "NV": "32", "NH": "33",
    "NJ": "34", "NM": "35", "NY": "36", "NC": "37", "ND": "38",
    "OH": "39", "OK": "40", "OR": "41", "PA": "42", "RI": "44",
    "SC": "45", "SD": "46", "TN": "47", "TX": "48", "UT": "49",
    "VT": "50", "VA": "51", "WA": "53", "WV": "54", "WI": "55",
    "WY": "56"
}


def _get_bea_params(**kwargs) -> dict:
    """Build BEA API parameters with API key."""
    params = {"UserID": config.bea_api_key, "method": "GETDATA", "ResultFormat": "JSON"}
    params.update(kwargs)
    return params


def _normalize_state(state: str | None) -> str | None:
    """Convert state name or abbreviation to FIPS code."""
    if not state:
        return None
    state_upper = state.upper().strip()
    # Try abbreviation first
    if state_upper in STATE_ABBREV_TO_FIPS:
        return STATE_ABBREV_TO_FIPS[state_upper]
    # Try name
    if state_upper in STATE_NAME_TO_FIPS:
        return STATE_NAME_TO_FIPS[state_upper]
    # Try as FIPS directly
    if state_upper in STATE_FIPS:
        return state_upper
    return None


@mcp.tool()
async def get_gdp_data(frequency: str = "A", year: str | None = None) -> str:
    """Get US GDP data from the Bureau of Economic Analysis.

    Args:
        frequency: Data frequency - 'A' (annual), 'Q' (quarterly), or 'M' (monthly)
        year: Specific year(s) to retrieve (e.g., '2022' or '2020,2021,2022').
              If None, returns most recent data.

    Returns:
        GDP data including current dollar GDP and percent change
    """
    if not config.bea_api_key:
        return "Error: BEA API key not configured. Set BEA_API_KEY environment variable."

    # Table 1.1.5: Gross Domestic Product (current dollars)
    # Table 1.1.1: Percent Change from Preceding Period
    table_name = "T10105" if frequency == "M" else ("T10101" if frequency == "Q" else "T10101")
    
    params = _get_bea_params(
        DatasetName="NIPA",
        TableName=table_name,
        Frequency=frequency,
        Year=year if year else "LASTEST",
    )

    try:
        data = await fetch_json(BEA_BASE, params=params)
        
        if "BEAAPI" not in data or "Results" not in data.get("BEAAPI", {}):
            error_msg = data.get("BEAAPI", {}).get("Error", {}).get("APIErrorDescription", "Unknown error")
            return f"BEA API Error: {error_msg}"
        
        results = data["BEAAPI"]["Results"]
        if "Data" not in results:
            return "No data returned from BEA API"
        
        items = results["Data"]
        if not items:
            return "No GDP data found for the specified parameters"
        
        # Format results
        lines = [f"**US GDP Data** (Frequency: {frequency})\n"]
        
        for item in items[:10]:  # Limit results
            line_item = item.get("LineDescription", "Unknown")
            time_period = item.get("TimePeriod", "N/A")
            value = item.get("DataValue", "N/A")
            
            # Clean up value formatting
            if value and value != "(NA)":
                try:
                    val_num = float(value.replace(",", ""))
                    if val_num > 1e9:
                        value = f"${val_num/1e9:.2f} billion"
                    else:
                        value = f"${val_num:,.0f}"
                except ValueError:
                    pass
            
            lines.append(f"- **{line_item}** ({time_period}): {value}")
        
        return "\n".join(lines)
        
    except Exception as e:
        return f"Error fetching GDP data: {str(e)}"


@mcp.tool()
async def get_personal_income(state: str | None = None, year: str | None = None) -> str:
    """Get personal income data by state from the Bureau of Economic Analysis.

    Args:
        state: State name (e.g., 'California'), abbreviation (e.g., 'CA'), or None for all states
        year: Specific year(s) to retrieve (e.g., '2022'). If None, returns most recent data.

    Returns:
        Personal income and per capita personal income data
    """
    if not config.bea_api_key:
        return "Error: BEA API key not configured. Set BEA_API_KEY environment variable."

    state_fips = _normalize_state(state) if state else None
    
    params = _get_bea_params(
        DatasetName="Regional",
        TableName="SARPI",
        LineCode="1",  # Personal income
        GeoFIPS=state_fips if state_fips else "STATE",
        Year=year if year else "LASTEST",
    )

    try:
        data = await fetch_json(BEA_BASE, params=params)
        
        if "BEAAPI" not in data or "Results" not in data.get("BEAAPI", {}):
            error_msg = data.get("BEAAPI", {}).get("Error", {}).get("APIErrorDescription", "Unknown error")
            return f"BEA API Error: {error_msg}"
        
        results = data["BEAAPI"]["Results"]
        if "Data" not in results:
            return "No data returned from BEA API"
        
        items = results["Data"]
        if not items:
            return "No personal income data found for the specified parameters"
        
        # Format results
        location = state if state else "All States"
        lines = [f"**Personal Income Data for {location}**\n"]
        
        for item in items[:20]:  # Limit results
            geo_name = item.get("GeoName", "Unknown")
            time_period = item.get("TimePeriod", "N/A")
            value = item.get("DataValue", "N/A")
            
            # Clean up value formatting
            if value and value != "(NA)":
                try:
                    val_num = float(value.replace(",", ""))
                    if val_num > 1e6:
                        value = f"${val_num/1e6:.1f} million"
                    else:
                        value = f"${val_num:,.0f}"
                except ValueError:
                    pass
            
            lines.append(f"- **{geo_name}** ({time_period}): {value}")
        
        return "\n".join(lines)
        
    except Exception as e:
        return f"Error fetching personal income data: {str(e)}"


@mcp.tool()
async def get_regional_employment(state: str | None = None, metro_area: str | None = None) -> str:
    """Get regional employment data from the Bureau of Economic Analysis.

    Args:
        state: State name (e.g., 'California') or abbreviation (e.g., 'CA')
        metro_area: Metropolitan Statistical Area name (e.g., 'New York-Newark-Jersey City')
                    Note: If provided, state is ignored

    Returns:
        Total employment, wages, and salary data for the specified region
    """
    if not config.bea_api_key:
        return "Error: BEA API key not configured. Set BEA_API_KEY environment variable."

    # Determine geography
    if metro_area:
        # MSA level - would need to look up MSA code
        # For now, return error indicating MSA lookup needed
        geo_fips = "MSA"
        location_name = metro_area
    elif state:
        state_fips = _normalize_state(state)
        if not state_fips:
            return f"Error: Could not find state '{state}'. Please use full state name or 2-letter abbreviation."
        geo_fips = state_fips
        location_name = state
    else:
        geo_fips = "STATE"
        location_name = "All States"

    params = _get_bea_params(
        DatasetName="Regional",
        TableName="SAEMP25",
        LineCode="10",  # Total employment
        GeoFIPS=geo_fips,
        Year="LASTEST",
    )

    try:
        data = await fetch_json(BEA_BASE, params=params)
        
        if "BEAAPI" not in data or "Results" not in data.get("BEAAPI", {}):
            error_msg = data.get("BEAAPI", {}).get("Error", {}).get("APIErrorDescription", "Unknown error")
            return f"BEA API Error: {error_msg}"
        
        results = data["BEAAPI"]["Results"]
        if "Data" not in results:
            return "No data returned from BEA API"
        
        items = results["Data"]
        if not items:
            return "No employment data found for the specified parameters"
        
        # Format results
        lines = [f"**Regional Employment Data for {location_name}**\n"]
        
        for item in items[:20]:  # Limit results
            geo_name = item.get("GeoName", "Unknown")
            time_period = item.get("TimePeriod", "N/A")
            value = item.get("DataValue", "N/A")
            
            # Clean up value formatting
            if value and value != "(NA)":
                try:
                    val_num = float(value.replace(",", ""))
                    if val_num > 1e6:
                        value = f"{val_num/1e6:.2f} million"
                    else:
                        value = f"{val_num:,.0f}"
                except ValueError:
                    pass
            
            lines.append(f"- **{geo_name}** ({time_period}): {value} jobs")
        
        return "\n".join(lines)
        
    except Exception as e:
        return f"Error fetching employment data: {str(e)}"


@mcp.tool()
async def query_bea(
    dataset: str,
    table_name: str,
    line_code: str = "",
    geo_fips: str = "",
    year: str = "LASTEST",
    frequency: str = "A"
) -> dict:
    """Make a raw query to the BEA API.

    Args:
        dataset: Dataset name (e.g., 'NIPA', 'Regional', 'NIUnderlyingDetail')
        table_name: Table name (e.g., 'T10101', 'SARPI')
        line_code: Line code for specific data series
        geo_fips: Geography FIPS code (e.g., '00000' for US, '06' for California)
        year: Year(s) to retrieve (e.g., '2022' or 'ALL')
        frequency: Data frequency - 'A', 'Q', or 'M' (for NIPA datasets)

    Returns:
        Raw JSON response from BEA API
    """
    if not config.bea_api_key:
        raise Exception("BEA API key not configured. Set BEA_API_KEY environment variable.")

    params = _get_bea_params(
        DatasetName=dataset,
        TableName=table_name,
        Year=year,
    )
    
    if line_code:
        params["LineCode"] = line_code
    if geo_fips:
        params["GeoFIPS"] = geo_fips
    if dataset == "NIPA":
        params["Frequency"] = frequency

    return await fetch_json(BEA_BASE, params=params)