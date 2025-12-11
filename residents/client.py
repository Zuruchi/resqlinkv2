# residents/client.py
import requests
from django.conf import settings

BASE_URL = settings.RESIDENTS_API_BASE_URL
API_TOKEN = settings.RESIDENTS_API_TOKEN


def _headers():
    headers = {
        "Accept": "application/json",
    }
    if API_TOKEN:
        # Adjust auth scheme if the external API uses something else
        headers["Authorization"] = f"Bearer {API_TOKEN}"
    return headers


def search_residents(query, barangay=None):
    """
    Call the external Residents API to search for residents.
    Adjust endpoint and params based on real API.
    """
    params = {"q": query}
    if barangay:
        params["barangay"] = barangay

    url = f"{BASE_URL}/residents/"
    resp = requests.get(url, params=params, headers=_headers(), timeout=5)
    resp.raise_for_status()
    return resp.json()


def get_resident(resident_id):
    """
    Get a single resident by ID from the external API.
    """
    url = f"{BASE_URL}/residents/{resident_id}/"
    resp = requests.get(url, headers=_headers(), timeout=5)
    resp.raise_for_status()
    return resp.json()