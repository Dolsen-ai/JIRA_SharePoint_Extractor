"""
sharepoint_client.py
--------------------
MSAL-based Microsoft Graph API client for SharePoint discovery and document
retrieval.

Authentication modes supported
--------------------------------
1. client_credentials  — App-only (client secret). Blocked by some Conditional
                         Access policies (AADSTS53003).
2. certificate         — App-only with X.509 certificate credential (RS256 JWT
                         assertion).  More resilient to CA policies.
3. workload_identity_federation — Uses a federated identity credential (e.g.
                         GitHub OIDC token) to exchange for an Entra ID access
                         token without a secret or certificate stored locally.
                         Preferred mode for SOC2/enterprise environments.

Service principal: SP_JRA_SHAREPOINTJIRAEXTRACTIONVSCODE_NP
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import msal
import requests


_DEFAULT_SCOPES = ["https://graph.microsoft.com/.default"]
_GRAPH_BASE = "https://graph.microsoft.com/v1.0"


class SharePointClientError(Exception):
    """Raised when the client encounters an unrecoverable error."""


class SharePointClient:
    """Microsoft Graph API client for SharePoint operations.

    Parameters
    ----------
    tenant_id:
        Azure AD / Entra ID tenant GUID.
    client_id:
        Application (client) GUID registered in Entra ID.
    auth_mode:
        One of ``"client_credentials"``, ``"certificate"``, or
        ``"workload_identity_federation"``.
    client_secret:
        Required when *auth_mode* is ``"client_credentials"``.
    certificate_thumbprint:
        SHA-1 thumbprint of the X.509 certificate (hex string).
        Required when *auth_mode* is ``"certificate"``.
    private_key_pem:
        PEM-encoded RSA private key string (or file path).
        Required when *auth_mode* is ``"certificate"``.
    federated_token:
        A valid OIDC/JWT token issued by the external identity provider
        (e.g. GitHub Actions).  Required when *auth_mode* is
        ``"workload_identity_federation"``.
    scopes:
        OAuth 2.0 scopes.  Defaults to ``["https://graph.microsoft.com/.default"]``.
    graph_base_url:
        Override for the Microsoft Graph base URL (useful for testing).
    """

    def __init__(
        self,
        tenant_id: str,
        client_id: str,
        auth_mode: str = "workload_identity_federation",
        *,
        client_secret: str | None = None,
        certificate_thumbprint: str | None = None,
        private_key_pem: str | None = None,
        federated_token: str | None = None,
        scopes: list[str] | None = None,
        graph_base_url: str = _GRAPH_BASE,
    ) -> None:
        self._tenant_id = tenant_id
        self._client_id = client_id
        self._auth_mode = auth_mode
        self._client_secret = client_secret
        self._certificate_thumbprint = certificate_thumbprint
        self._private_key_pem = self._resolve_pem(private_key_pem)
        self._federated_token = federated_token
        self._scopes = scopes or _DEFAULT_SCOPES
        self._graph_base = graph_base_url.rstrip("/")
        self._token_cache = msal.TokenCache()
        self._app: msal.ClientApplication | None = None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_pem(value: str | None) -> str | None:
        """Return PEM content — resolving file path if *value* is a path."""
        if value is None:
            return None
        path = Path(value)
        if path.exists() and path.is_file():
            return path.read_text(encoding="utf-8")
        return value

    def _authority(self) -> str:
        return f"https://login.microsoftonline.com/{self._tenant_id}"

    def _build_app(self) -> msal.ClientApplication:
        """Construct and cache an MSAL *ConfidentialClientApplication*."""
        if self._app is not None:
            return self._app

        if self._auth_mode == "client_credentials":
            if not self._client_secret:
                raise SharePointClientError(
                    "client_secret is required for auth_mode='client_credentials'."
                )
            self._app = msal.ConfidentialClientApplication(
                self._client_id,
                authority=self._authority(),
                client_credential=self._client_secret,
                token_cache=self._token_cache,
            )

        elif self._auth_mode == "certificate":
            if not self._certificate_thumbprint or not self._private_key_pem:
                raise SharePointClientError(
                    "certificate_thumbprint and private_key_pem are required "
                    "for auth_mode='certificate'."
                )
            self._app = msal.ConfidentialClientApplication(
                self._client_id,
                authority=self._authority(),
                client_credential={
                    "thumbprint": self._certificate_thumbprint,
                    "private_key": self._private_key_pem,
                },
                token_cache=self._token_cache,
            )

        elif self._auth_mode == "workload_identity_federation":
            if not self._federated_token:
                raise SharePointClientError(
                    "federated_token is required for "
                    "auth_mode='workload_identity_federation'."
                )
            # MSAL supports federated identity via a client_assertion callable.
            self._app = msal.ConfidentialClientApplication(
                self._client_id,
                authority=self._authority(),
                client_credential={
                    "client_assertion": self._federated_token,
                },
                token_cache=self._token_cache,
            )

        else:
            raise SharePointClientError(
                f"Unknown auth_mode: '{self._auth_mode}'. "
                "Choose 'client_credentials', 'certificate', or "
                "'workload_identity_federation'."
            )

        return self._app

    def _get_token(self) -> str:
        """Acquire an OAuth 2.0 access token (app-only / client credentials flow)."""
        app = self._build_app()
        result = app.acquire_token_for_client(scopes=self._scopes)
        if "access_token" not in result:
            error = result.get("error", "unknown_error")
            description = result.get("error_description", "No description.")
            raise SharePointClientError(
                f"Failed to acquire token [{error}]: {description}"
            )
        return result["access_token"]

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._get_token()}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Perform an authenticated GET against the Graph API."""
        url = f"{self._graph_base}/{path.lstrip('/')}"
        response = requests.get(url, headers=self._headers(), params=params, timeout=30)
        if not response.ok:
            raise SharePointClientError(
                f"Graph API error {response.status_code} for {url}: "
                f"{response.text[:400]}"
            )
        return response.json()

    # ------------------------------------------------------------------
    # Public SharePoint API
    # ------------------------------------------------------------------

    def list_sites(self, search: str = "*") -> list[dict[str, Any]]:
        """Return a list of SharePoint sites matching *search*.

        Parameters
        ----------
        search:
            Site search query string.  Use ``"*"`` to enumerate all sites.

        Returns
        -------
        list of dict
            Each dict contains at minimum ``id``, ``displayName``, and
            ``webUrl`` keys.
        """
        data = self._get("sites", params={"search": search})
        return data.get("value", [])

    def get_site(self, site_id: str) -> dict[str, Any]:
        """Return metadata for a specific SharePoint site."""
        return self._get(f"sites/{site_id}")

    def list_drives(self, site_id: str) -> list[dict[str, Any]]:
        """Return the document libraries (drives) for a SharePoint site."""
        data = self._get(f"sites/{site_id}/drives")
        return data.get("value", [])

    def list_drive_items(
        self,
        drive_id: str,
        folder_id: str = "root",
        recursive: bool = False,
    ) -> list[dict[str, Any]]:
        """Return items (files and folders) in a drive folder.

        Parameters
        ----------
        drive_id:
            The drive (document library) ID.
        folder_id:
            The folder item ID, or ``"root"`` for the root folder.
        recursive:
            If ``True``, traverse sub-folders and return all items.

        Returns
        -------
        list of dict
            Each dict is a Graph ``driveItem`` resource.
        """
        path = (
            f"drives/{drive_id}/root/children"
            if folder_id == "root"
            else f"drives/{drive_id}/items/{folder_id}/children"
        )
        items: list[dict[str, Any]] = []
        while path:
            data = self._get(path)
            page_items: list[dict[str, Any]] = data.get("value", [])
            items.extend(page_items)

            if recursive:
                for item in page_items:
                    if "folder" in item:
                        items.extend(
                            self.list_drive_items(drive_id, item["id"], recursive=True)
                        )

            # Follow @odata.nextLink for server-side pagination.
            next_link: str | None = data.get("@odata.nextLink")
            if next_link:
                path = next_link.replace(self._graph_base + "/", "")
            else:
                path = ""

        return items

    def search_files(
        self,
        site_id: str,
        keyword: str,
        max_results: int = 200,
    ) -> list[dict[str, Any]]:
        """Search for files within a SharePoint site by keyword.

        Uses the Graph ``/search/query`` endpoint so the search is handled
        server-side (full-text index).

        Parameters
        ----------
        site_id:
            The SharePoint site ID to scope the search.
        keyword:
            The search term (e.g. ``"FSRT"``).
        max_results:
            Maximum number of results to return.

        Returns
        -------
        list of dict
            Simplified hit objects with ``name``, ``webUrl``, and ``id``.
        """
        payload = {
            "requests": [
                {
                    "entityTypes": ["driveItem"],
                    "query": {"queryString": keyword},
                    "from": 0,
                    "size": min(max_results, 500),
                    "fields": ["id", "name", "webUrl", "lastModifiedDateTime"],
                    "scopes": [{"siteId": site_id}],
                }
            ]
        }
        url = f"{self._graph_base}/search/query"
        response = requests.post(
            url, headers=self._headers(), json=payload, timeout=30
        )
        if not response.ok:
            raise SharePointClientError(
                f"Search API error {response.status_code}: {response.text[:400]}"
            )
        results: list[dict[str, Any]] = []
        for hit_container in response.json().get("value", []):
            for response_item in hit_container.get("hitsContainers", []):
                for hit in response_item.get("hits", []):
                    results.append(hit.get("resource", hit))
        return results[:max_results]

    def download_file(self, drive_id: str, item_id: str) -> bytes:
        """Download and return the raw bytes of a file from OneDrive/SharePoint.

        Parameters
        ----------
        drive_id:
            The document library drive ID.
        item_id:
            The ``driveItem`` ID.

        Returns
        -------
        bytes
            Raw file content.
        """
        url = f"{self._graph_base}/drives/{drive_id}/items/{item_id}/content"
        response = requests.get(
            url,
            headers={"Authorization": f"Bearer {self._get_token()}"},
            allow_redirects=True,
            timeout=60,
        )
        if not response.ok:
            raise SharePointClientError(
                f"Download error {response.status_code} for item {item_id}: "
                f"{response.text[:400]}"
            )
        return response.content

    # ------------------------------------------------------------------
    # Factory / class methods
    # ------------------------------------------------------------------

    @classmethod
    def from_config(
        cls,
        config_path: str | os.PathLike = "SharePoint_Graph.json",
        *,
        client_secret: str | None = None,
        federated_token: str | None = None,
    ) -> "SharePointClient":
        """Instantiate from *SharePoint_Graph.json* config file.

        Secrets (client_secret, federated_token, private_key PEM path) must be
        supplied at runtime via arguments or environment variables — they are
        **never** stored in the config file.

        Environment variable overrides
        --------------------------------
        ``SP_CLIENT_SECRET``     — client secret (client_credentials mode)
        ``SP_FEDERATED_TOKEN``   — OIDC token (workload_identity_federation mode)
        ``SP_PRIVATE_KEY_PATH``  — path to PEM key file (certificate mode)

        Parameters
        ----------
        config_path:
            Path to the JSON configuration file.
        client_secret:
            Client secret for ``client_credentials`` auth mode.
        federated_token:
            External OIDC token for ``workload_identity_federation`` auth mode.

        Returns
        -------
        SharePointClient
        """
        with open(config_path, encoding="utf-8") as fh:
            cfg: dict[str, Any] = json.load(fh)

        tenant_id = cfg["tenant_id"]
        client_id = cfg["client_id"]
        auth_mode = cfg.get("auth_mode", "workload_identity_federation")
        scopes = cfg.get("scopes", _DEFAULT_SCOPES)

        resolved_secret = (
            client_secret
            or os.environ.get("SP_CLIENT_SECRET")
        )
        resolved_federated_token = (
            federated_token
            or os.environ.get("SP_FEDERATED_TOKEN")
        )

        cert_cfg: dict[str, str] = cfg.get("certificate", {})
        thumbprint = cert_cfg.get("thumbprint")
        pem_path = (
            cert_cfg.get("private_key_path")
            or os.environ.get("SP_PRIVATE_KEY_PATH")
        )

        return cls(
            tenant_id=tenant_id,
            client_id=client_id,
            auth_mode=auth_mode,
            client_secret=resolved_secret,
            certificate_thumbprint=thumbprint,
            private_key_pem=pem_path,
            federated_token=resolved_federated_token,
            scopes=scopes,
        )
