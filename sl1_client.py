"""
ScienceLogic SL1 API client.
Handles authentication and HTTP calls to the SL1 REST API + GQL endpoint.
"""
import os
import json
import urllib3
import requests
from requests.auth import HTTPBasicAuth

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class SL1Error(Exception):
    """Raised when an SL1 API call fails."""


class SL1Client:
    """REST + GQL client for ScienceLogic SL1 (Skylar One) 12.x."""

    def __init__(self, base_url=None, username=None, password=None,
                 verify_ssl=None, timeout=60):
        self.base_url = (base_url or os.getenv("SL1_URL", "")).rstrip("/")
        self.username = username or os.getenv("SL1_USER", "")
        self.password = password or os.getenv("SL1_PASS", "")
        verify = os.getenv("SL1_VERIFY_SSL", "false").lower()
        self.verify_ssl = verify_ssl if verify_ssl is not None else (verify == "true")
        self.timeout = timeout

        if not self.base_url or not self.username or not self.password:
            raise SL1Error(
                "SL1 connection settings are missing. Set SL1_URL, SL1_USER "
                "and SL1_PASS (in a .env file or environment variables)."
            )

    def _auth(self):
        return HTTPBasicAuth(self.username, self.password)

    def _url(self, path):
        if path.startswith("http"):
            return path
        if not path.startswith("/"):
            path = "/" + path
        return self.base_url + path

    def _unwrap(self, data):
        if isinstance(data, dict) and "result_set" in data:
            return data["result_set"]
        return data

    def get(self, path, params=None):
        try:
            r = requests.get(
                self._url(path), auth=self._auth(), verify=self.verify_ssl,
                params=params, timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise SL1Error(f"GET {path} failed: {exc}") from exc

        if r.status_code != 200:
            raise SL1Error(f"GET {path} returned {r.status_code}: {r.text[:500]}")
        return self._unwrap(r.json())

    def post(self, path, json_body=None):
        try:
            r = requests.post(
                self._url(path), auth=self._auth(), verify=self.verify_ssl,
                json=json_body, timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise SL1Error(f"POST {path} failed: {exc}") from exc

        if not (200 <= r.status_code <= 202):
            raise SL1Error(f"POST {path} returned {r.status_code}: {r.text[:500]}")
        try:
            return r.json()
        except ValueError:
            return {"status": "accepted", "body": r.text[:500]}

    def gql(self, query):
        try:
            r = requests.post(
                self._url("/gql"), auth=self._auth(), verify=self.verify_ssl,
                json={"query": query}, timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise SL1Error(f"GQL query failed: {exc}") from exc

        if r.status_code != 200:
            raise SL1Error(f"GQL returned {r.status_code}: {r.text[:500]}")
        data = r.json()
        if "errors" in data:
            raise SL1Error(f"GQL errors: {json.dumps(data['errors'])}")
        return data.get("data")
