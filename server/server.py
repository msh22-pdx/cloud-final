"""
Author: Matthew Hernandez
File: server.py
City Explorer MCP Server (using FastMCP)

This server exposes the following tools:
- geocode
- search_places
- get_route
- distance_matrix

The tools wrap Google Maps Platform APIs via gcp_api.py

This server is to be deployed on Cloud Run and accessed by the client agent.
"""

import os
import sys
import gcp_api
from fastmcp import FastMCP

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("city-explorer")

# Initialize FastMCP server
mcp = FastMCP("city-explorer", stateless_http=True)


# MCP tool definitions
@mcp.tool()
def geocode(address: str):
    """Convert an address into latitude/longitude."""
    return gcp_api.geocode_address(address)

@mcp.tool()
def search_places(query: str, lat: float, lng: float, radius: int):
    """
    Search for nearby places around a geographic coordinate.

    Typical usage by the agent:
    1. Geocode a reference location (e.g., "Portland State University")
    2. Call search_places() with a keyword such as "pizza" or "coffee"
    """
    return gcp_api.search_places(query, lat, lng, radius)

@mcp.tool()
def get_route(origin: str, destination: str, mode: str = "driving"):
    """
    Retrieve route information between two locations.

    Supports travel modes:
    - driving
    - walking
    - bicycling
    - transit (if enabled on the Google Maps API key)
    """
    return gcp_api.get_route(origin, destination, mode)

@mcp.tool()
def distance_matrix(origin: str, destinations: list[str], mode: str = "driving"):
    """
    Compute travel time and distance between one origin and multiple destinations.

    Useful for ranking:
    - nearby restaurants
    - fastest routes
    - closest points of interest
    """
    return gcp_api.distance_matrix(origin, destinations, mode)


# Main entry point
# Server runs using FastMCP's built-in HTTP transport
if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    port = int(os.environ.get("PORT", "8080"))
    logger.info(f"Starting server on 0.0.0.0:{port} (HTTP)...")
    
    mcp.run(transport="http", host="0.0.0.0", port=port, path="/mcp/")
