import logging
from typing import Optional

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def fetch_resident_from_external_api(external_id: str) -> Optional[dict]:
  """
  Call the external Residents API to resolve a resident by external_id.

  Expected response shape (example, adjust to your real API):
    {
      "id": "EXT-123",
      "full_name": "Vic Whatever",
      "barangay_name": "Barangay 1",
      "phone": "0917...",
      "address": "Somewhere..."
    }
  """
  base_url = getattr(settings, "RESIDENTS_API_BASE_URL", None)
  api_key = getattr(settings, "RESIDENTS_API_KEY", None)

  if not base_url:
    logger.warning("RESIDENTS_API_BASE_URL is not configured.")
    return None

  url = f"{base_url.rstrip('/')}/residents/{external_id}/"
  headers = {}
  if api_key:
    headers["Authorization"] = f"Bearer {api_key}"

  try:
    resp = requests.get(url, headers=headers, timeout=5)
  except Exception as exc:
    logger.exception("Error calling Residents API: %s", exc)
    return None

  if resp.status_code != 200:
    logger.warning(
      "Residents API returned %s for external_id=%s",
      resp.status_code,
      external_id,
    )
    return None

  try:
    data = resp.json()
  except Exception as exc:
    logger.exception("Failed to parse Residents API JSON: %s", exc)
    return None

  return data