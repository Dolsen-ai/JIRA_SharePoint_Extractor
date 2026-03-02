"""
tests/test_sharepoint_client.py
--------------------------------
Unit tests for sharepoint_client.py.

Run with:
    pip install pytest pytest-mock msal requests
    pytest tests/test_sharepoint_client.py -v
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Ensure the repo root is on the path.
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sharepoint_client import SharePointClient, SharePointClientError


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

TENANT_ID = "test-tenant-00000000"
CLIENT_ID = "test-client-00000000"


@pytest.fixture()
def client_creds_client():
    """Client configured for client_credentials auth (no live secret needed)."""
    return SharePointClient(
        tenant_id=TENANT_ID,
        client_id=CLIENT_ID,
        auth_mode="client_credentials",
        client_secret="dummy-secret",
    )


@pytest.fixture()
def cert_client():
    """Client configured for certificate auth."""
    return SharePointClient(
        tenant_id=TENANT_ID,
        client_id=CLIENT_ID,
        auth_mode="certificate",
        certificate_thumbprint="AABBCC",
        private_key_pem="-----BEGIN RSA PRIVATE KEY-----\ndummy\n-----END RSA PRIVATE KEY-----",
    )


@pytest.fixture()
def wif_client():
    """Client configured for workload_identity_federation auth."""
    return SharePointClient(
        tenant_id=TENANT_ID,
        client_id=CLIENT_ID,
        auth_mode="workload_identity_federation",
        federated_token="eyJhbGci.dummy.token",
    )


# ---------------------------------------------------------------------------
# Constructor / validation tests
# ---------------------------------------------------------------------------

class TestSharePointClientInit:
    def test_missing_client_secret_raises(self):
        client = SharePointClient(
            tenant_id=TENANT_ID,
            client_id=CLIENT_ID,
            auth_mode="client_credentials",
        )
        with pytest.raises(SharePointClientError, match="client_secret is required"):
            client._build_app()

    def test_missing_cert_thumbprint_raises(self):
        client = SharePointClient(
            tenant_id=TENANT_ID,
            client_id=CLIENT_ID,
            auth_mode="certificate",
            private_key_pem="-----BEGIN RSA PRIVATE KEY-----\ndummy\n-----END RSA PRIVATE KEY-----",
        )
        with pytest.raises(SharePointClientError, match="certificate_thumbprint"):
            client._build_app()

    def test_missing_federated_token_raises(self):
        client = SharePointClient(
            tenant_id=TENANT_ID,
            client_id=CLIENT_ID,
            auth_mode="workload_identity_federation",
        )
        with pytest.raises(SharePointClientError, match="federated_token is required"):
            client._build_app()

    def test_unknown_auth_mode_raises(self):
        client = SharePointClient(
            tenant_id=TENANT_ID,
            client_id=CLIENT_ID,
            auth_mode="magic",
        )
        with pytest.raises(SharePointClientError, match="Unknown auth_mode"):
            client._build_app()

    def test_default_scopes(self):
        client = SharePointClient(
            tenant_id=TENANT_ID,
            client_id=CLIENT_ID,
            auth_mode="client_credentials",
            client_secret="s",
        )
        assert client._scopes == ["https://graph.microsoft.com/.default"]

    def test_custom_scopes(self):
        client = SharePointClient(
            tenant_id=TENANT_ID,
            client_id=CLIENT_ID,
            auth_mode="client_credentials",
            client_secret="s",
            scopes=["https://graph.microsoft.com/Sites.Read.All"],
        )
        assert client._scopes == ["https://graph.microsoft.com/Sites.Read.All"]


# ---------------------------------------------------------------------------
# PEM resolution
# ---------------------------------------------------------------------------

class TestResolvePem:
    def test_returns_none_for_none(self):
        assert SharePointClient._resolve_pem(None) is None

    def test_returns_string_if_not_a_file(self):
        pem = "-----BEGIN RSA PRIVATE KEY-----\ndummy\n-----END RSA PRIVATE KEY-----"
        assert SharePointClient._resolve_pem(pem) == pem

    def test_reads_file_if_path_exists(self, tmp_path: Path):
        pem_file = tmp_path / "key.pem"
        pem_content = "-----BEGIN RSA PRIVATE KEY-----\nFILE_CONTENT\n-----END RSA PRIVATE KEY-----"
        pem_file.write_text(pem_content, encoding="utf-8")
        assert SharePointClient._resolve_pem(str(pem_file)) == pem_content


# ---------------------------------------------------------------------------
# Token acquisition
# ---------------------------------------------------------------------------

class TestGetToken:
    def _mock_token_result(self, token: str = "mock-access-token"):
        return {"access_token": token, "token_type": "Bearer"}

    def _mock_error_result(self):
        return {
            "error": "invalid_client",
            "error_description": "Bad credentials.",
        }

    @patch("sharepoint_client.msal.ConfidentialClientApplication")
    def test_acquire_token_success(self, mock_app_class, client_creds_client):
        mock_app = MagicMock()
        mock_app.acquire_token_for_client.return_value = self._mock_token_result()
        mock_app_class.return_value = mock_app

        token = client_creds_client._get_token()
        assert token == "mock-access-token"

    @patch("sharepoint_client.msal.ConfidentialClientApplication")
    def test_acquire_token_failure_raises(self, mock_app_class, client_creds_client):
        mock_app = MagicMock()
        mock_app.acquire_token_for_client.return_value = self._mock_error_result()
        mock_app_class.return_value = mock_app

        with pytest.raises(SharePointClientError, match="invalid_client"):
            client_creds_client._get_token()


# ---------------------------------------------------------------------------
# Graph API calls
# ---------------------------------------------------------------------------

class TestGraphApiCalls:
    def _setup_mock_token(self, client):
        client._get_token = MagicMock(return_value="mock-token")

    @patch("sharepoint_client.requests.get")
    def test_list_sites(self, mock_get, client_creds_client):
        self._setup_mock_token(client_creds_client)
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.json.return_value = {
            "value": [
                {"id": "site1", "displayName": "Test Site", "webUrl": "https://example.sharepoint.com/sites/test"}
            ]
        }
        mock_get.return_value = mock_resp

        sites = client_creds_client.list_sites()
        assert len(sites) == 1
        assert sites[0]["displayName"] == "Test Site"

    @patch("sharepoint_client.requests.get")
    def test_list_sites_error_raises(self, mock_get, client_creds_client):
        self._setup_mock_token(client_creds_client)
        mock_resp = MagicMock()
        mock_resp.ok = False
        mock_resp.status_code = 403
        mock_resp.text = "Forbidden"
        mock_get.return_value = mock_resp

        with pytest.raises(SharePointClientError, match="403"):
            client_creds_client.list_sites()

    @patch("sharepoint_client.requests.get")
    def test_list_drives(self, mock_get, client_creds_client):
        self._setup_mock_token(client_creds_client)
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.json.return_value = {
            "value": [{"id": "drive1", "name": "Documents"}]
        }
        mock_get.return_value = mock_resp

        drives = client_creds_client.list_drives("site1")
        assert drives[0]["name"] == "Documents"

    @patch("sharepoint_client.requests.get")
    def test_list_drive_items_paginates(self, mock_get, client_creds_client):
        self._setup_mock_token(client_creds_client)
        page1 = MagicMock()
        page1.ok = True
        page1.json.return_value = {
            "value": [{"id": "item1", "name": "file1.docx"}],
            "@odata.nextLink": "https://graph.microsoft.com/v1.0/drives/d1/root/children?skiptoken=abc",
        }
        page2 = MagicMock()
        page2.ok = True
        page2.json.return_value = {
            "value": [{"id": "item2", "name": "file2.docx"}],
        }
        mock_get.side_effect = [page1, page2]

        items = client_creds_client.list_drive_items("d1")
        assert len(items) == 2
        assert items[1]["name"] == "file2.docx"

    @patch("sharepoint_client.requests.post")
    def test_search_files(self, mock_post, client_creds_client):
        self._setup_mock_token(client_creds_client)
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.json.return_value = {
            "value": [
                {
                    "hitsContainers": [
                        {
                            "hits": [
                                {"resource": {"id": "file1", "name": "FSRT_v1.docx", "webUrl": "https://example.sharepoint.com/FSRT_v1.docx"}}
                            ]
                        }
                    ]
                }
            ]
        }
        mock_post.return_value = mock_resp

        results = client_creds_client.search_files("site1", "FSRT")
        assert len(results) == 1
        assert results[0]["name"] == "FSRT_v1.docx"

    @patch("sharepoint_client.requests.get")
    def test_download_file(self, mock_get, client_creds_client):
        self._setup_mock_token(client_creds_client)
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.content = b"binary-file-content"
        mock_get.return_value = mock_resp

        data = client_creds_client.download_file("drive1", "item1")
        assert data == b"binary-file-content"


# ---------------------------------------------------------------------------
# from_config factory
# ---------------------------------------------------------------------------

class TestFromConfig:
    def _write_config(self, path: Path, extra: dict | None = None) -> None:
        cfg = {
            "tenant_id": TENANT_ID,
            "client_id": CLIENT_ID,
            "auth_mode": "workload_identity_federation",
            "scopes": ["https://graph.microsoft.com/.default"],
            "certificate": {"thumbprint": "", "private_key_path": ""},
        }
        if extra:
            cfg.update(extra)
        path.write_text(json.dumps(cfg), encoding="utf-8")

    def test_loads_from_config_file(self, tmp_path: Path):
        cfg_path = tmp_path / "SharePoint_Graph.json"
        self._write_config(cfg_path)
        client = SharePointClient.from_config(
            config_path=cfg_path, federated_token="tok"
        )
        assert client._tenant_id == TENANT_ID
        assert client._client_id == CLIENT_ID
        assert client._auth_mode == "workload_identity_federation"
        assert client._federated_token == "tok"

    def test_secret_from_env(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        cfg_path = tmp_path / "SharePoint_Graph.json"
        self._write_config(cfg_path, extra={"auth_mode": "client_credentials"})
        monkeypatch.setenv("SP_CLIENT_SECRET", "env-secret")
        client = SharePointClient.from_config(config_path=cfg_path)
        assert client._client_secret == "env-secret"

    def test_federated_token_from_env(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        cfg_path = tmp_path / "SharePoint_Graph.json"
        self._write_config(cfg_path)
        monkeypatch.setenv("SP_FEDERATED_TOKEN", "env-oidc-token")
        client = SharePointClient.from_config(config_path=cfg_path)
        assert client._federated_token == "env-oidc-token"

    def test_missing_config_raises_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            SharePointClient.from_config(config_path="/nonexistent/config.json")
