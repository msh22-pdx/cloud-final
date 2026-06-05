"""
Author: Matthew Hernandez
File: gcp_api.py
Wrapper around Google Maps Platform APIs:
- Geocoding API
- Places API (Nearby Search)
- Directions / Distance Matrix API

This module centralizes all direct communication with Google Maps services.
It simplifies the MCP server logic and makes debugging easier.

Each function:
- Logs the incoming request
- Calls the appropriate Google Maps endpoint
- Wraps the result in a consistent {success, results|error} structure
"""

import logging
import os
import googlemaps

# Helper to get the client only when needed (Lazy Loading)
def get_client():
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        # Log error but don't crash immediately on import
        logging.error("GOOGLE_API_KEY not set in environment.")
        raise ValueError("GOOGLE_API_KEY not set")
    return googlemaps.Client(key=api_key)


def geocode_address(address: str):
    """
    Convert a human-readable address into geographic coordinates (lat/lng).

    Used by the LLM when resolving locations like:
    "near Powell's Books" -> coordinates.

    Returns:
        { "success": True, "results": [...] }
        or
        { "success": False, "error": "..." }
    """
    logging.info(f"[geocode_address] address={address}")
    try:
        gmaps = get_client()
        result = gmaps.geocode(address)
        return {"success": True, "results": result}
    except Exception as e:
        logging.error(f"[geocode_address] ERROR: {e}")
        return {"success": False, "error": str(e)}


def search_places(query: str, lat: float, lng: float, radius: int):
    """
    Search for nearby places using a keyword query and a radius around a
    geographic coordinate.

    Typical workflow for the agent:
    1. Geocode user-provided reference point.
    2. Call search_places(lat/lng) with a query like "sushi", "coffee", etc.

    Returns:
        { "success": True, "results": {...} }
        or
        { "success": False, "error": "..." }
    """
    logging.info(
        f"[search_places] query={query}, lat={lat}, lng={lng}, radius={radius}"
    )
    try:
        gmaps = get_client()
        result = gmaps.places_nearby(
            location=(lat, lng),
            radius=radius,
            keyword=query
        )
        return {"success": True, "results": result}
    except Exception as e:
        logging.error(f"[search_places] ERROR: {e}")
        return {"success": False, "error": str(e)}


def get_route(origin: str, destination: str, mode: str = "driving"):
    """
    Get detailed route information between two places using a specified mode
    (driving, walking, bicycling, etc.).

    The agent uses this to answer:
    - "How long does it take to walk from X to Y?"
    - "Give me driving directions from A to B."

    Returns:
        { "success": True, "results": [...] }
        or
        { "success": False, "error": "..." }
    """
    logging.info(
        f"[get_route] origin={origin}, destination={destination}, mode={mode}"
    )
    try:
        gmaps = get_client()
        result = gmaps.directions(origin, destination, mode=mode)
        return {"success": True, "results": result}
    except Exception as e:
        logging.error(f"[get_route] ERROR: {e}")
        return {"success": False, "error": str(e)}


def distance_matrix(origin: str, destinations: list[str], mode: str = "driving"):
    """
    Compute distance and travel time between a single origin and multiple
    destinations.

    This helps the agent answer ranking questions like:
    - "Which donut shop is closest to my hotel?"
    - "Compare travel times to these three restaurants."

    Returns:
        { "success": True, "results": {...} }
        or
        { "success": False, "error": "..." }
    """
    logging.info(
        f"[distance_matrix] origin={origin}, destinations={destinations}, mode={mode}"
    )
    try:
        gmaps = get_client()
        result = gmaps.distance_matrix([origin], destinations, mode=mode)
        return {"success": True, "results": result}
    except Exception as e:
        logging.error(f"[distance_matrix] ERROR: {e}")
        return {"success": False, "error": str(e)}
