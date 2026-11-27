from decimal import Decimal

import requests
from geopy.exc import GeopyError
from geopy.extra.rate_limiter import RateLimiter
from geopy.geocoders import Nominatim

OSRM_URL = "https://router.project-osrm.org/route/v1/driving"
METERS_PER_MILE = Decimal("1609.344")

geolocator = Nominatim(user_agent="sswad-cybr8470")
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)


class MapError(Exception):
    pass


def find(address):
    try:
        place = geocode(address)
    except GeopyError:
        place = None
    if place is None:
        raise MapError("We could not find this address. Check the street, city and ZIP code.")
    return place.latitude, place.longitude


def road_miles(lat1, lon1, lat2, lon2):
    url = f"{OSRM_URL}/{lon1},{lat1};{lon2},{lat2}"
    try:
        response = requests.get(url, params={"overview": "false"}, timeout=10)
        response.raise_for_status()
        meters = response.json()["routes"][0]["distance"]
    except (requests.RequestException, ValueError, KeyError, IndexError):
        raise MapError("The map service did not answer. Try again in a minute.")

    miles = Decimal(str(meters)) / METERS_PER_MILE
    return round(miles, 1)
