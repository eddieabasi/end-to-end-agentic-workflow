"""Secret loading with environment fallback and optional Secret Manager."""

from __future__ import annotations

import logging
import os

logger = logging.getLogger("workflow.secrets")


def load_secret(name: str, default: str = "") -> str:
    """Return a secret from the environment, or Secret Manager when configured.

    Local runs never contact GCP. When SECRET_MANAGER_PROJECT and a secret id
    are both set, the Secret Manager client is imported lazily. A failed remote
    read falls back to the environment so a misconfigured laptop still starts,
    and the failure is logged without the secret value.
    """
    env_value = os.environ.get(name, default)
    project = os.environ.get("SECRET_MANAGER_PROJECT", "")
    secret_id = os.environ.get("API_KEY_SECRET_ID", "") if name == "API_KEY" else ""
    if not project or not secret_id:
        return env_value

    try:
        from google.cloud import secretmanager  # type: ignore[import-not-found]
    except ImportError:
        logger.warning("secret_manager_unavailable secret=%s", name)
        return env_value

    try:
        client = secretmanager.SecretManagerServiceClient()
        path = f"projects/{project}/secrets/{secret_id}/versions/latest"
        response = client.access_secret_version(request={"name": path})
        return response.payload.data.decode("utf-8")
    except Exception:
        logger.exception("secret_manager_read_failed secret=%s", name)
        return env_value
