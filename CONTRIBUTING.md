# Contributing to MCP Civic Data

Thank you for your interest in contributing to MCP Civic Data! This document provides guidelines and instructions for contributing.

## 🚀 Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/YOUR_USERNAME/mcp-civic-data.git`
3. Create a virtual environment: `python -m venv venv`
4. Activate it: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Windows)
5. Install in development mode: `pip install -e .`

## 📝 Adding a New Data Source

To add a new government or open data API:

1. **Create a new module** in `src/mcp_govt_api/sources/`
2. **Implement the required methods:**
   - `search()` - Search for data
   - `get_details()` - Get detailed information
   - `get_raw()` - Raw API access
3. **Add tests** in `tests/`
4. **Update documentation** in README.md
5. **Submit a Pull Request**

### Data Source Template

```python
"""New Data Source Integration."""
from typing import Any
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("new-source")

BASE_URL = "https://api.example.gov"

@mcp.tool()
async def search_new_source(query: str) -> str:
    """Search the new data source.
    
    Args:
        query: Search query string
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/search?q={query}")
        return response.json()
```

## 🧪 Testing

Run tests with pytest:

```bash
pytest tests/ -v
```

## 📋 Code Style

- Follow PEP 8 guidelines
- Use type hints where possible
- Add docstrings to all public functions
- Keep functions focused and small

## 🐛 Reporting Issues

When reporting issues, please include:

- Python version
- Operating system
- Steps to reproduce
- Expected vs actual behavior
- Error messages (if any)

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.

## 🙏 Acknowledgments

Thank you for helping make government data more accessible to AI agents!
