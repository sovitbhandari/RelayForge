from typing import Any, cast

import httpx

from relayforge.config import Settings
from relayforge.errors import AppError


def _as_dict(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise AppError("support_unavailable", "Simulated support API returned an invalid payload.", 503)
    return cast(dict[str, Any], payload)


def _as_items(payload: Any) -> list[dict[str, Any]]:
    data = _as_dict(payload)
    items = data.get("items")
    if not isinstance(items, list):
        raise AppError("support_unavailable", "Simulated support API returned an invalid payload.", 503)
    return [cast(dict[str, Any], item) for item in items if isinstance(item, dict)]


class NorthstarSupportClient:
    """HTTP client for the clearly labeled simulated Northstar support API."""

    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.northstar_sim_url.rstrip("/")
        self.timeout = 5.0

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.request(method, f"{self.base_url}{path}", **kwargs)
        except httpx.TimeoutException as exc:
            raise AppError("support_timeout", "Simulated support API timed out.", 504) from exc
        except httpx.HTTPError as exc:
            raise AppError("support_unavailable", "Simulated support API is unavailable.", 503) from exc
        return response

    def health(self) -> dict[str, Any]:
        response = self._request("GET", "/health")
        if response.status_code != 200:
            raise AppError("support_unavailable", "Simulated support API is unavailable.", 503)
        return _as_dict(response.json())

    def list_tickets(self) -> list[dict[str, Any]]:
        response = self._request("GET", "/sim/v1/tickets")
        if response.status_code != 200:
            raise AppError("support_unavailable", "Unable to list simulated tickets.", 503)
        return _as_items(response.json())

    def get_ticket(self, ticket_id: str) -> dict[str, Any]:
        response = self._request("GET", f"/sim/v1/tickets/{ticket_id}")
        if response.status_code == 404:
            raise AppError("not_found", "Simulated ticket not found.", 404)
        if response.status_code >= 500:
            raise AppError("support_unavailable", "Simulated support API failed to return the ticket.", 503)
        if response.status_code != 200:
            raise AppError("support_unavailable", "Unable to retrieve simulated ticket.", 503)
        return _as_dict(response.json())

    def get_customer(self, customer_id: str) -> dict[str, Any]:
        response = self._request("GET", f"/sim/v1/customers/{customer_id}")
        if response.status_code == 404:
            raise AppError("not_found", "Simulated customer not found.", 404)
        if response.status_code != 200:
            raise AppError("support_unavailable", "Unable to retrieve simulated customer.", 503)
        return _as_dict(response.json())

    def search_incidents(self, query: str) -> list[dict[str, Any]]:
        response = self._request("GET", "/sim/v1/incidents", params={"q": query})
        if response.status_code != 200:
            raise AppError("support_unavailable", "Unable to search simulated incidents.", 503)
        return _as_items(response.json())

    def add_response(self, ticket_id: str, body: str, idempotency_key: str) -> dict[str, Any]:
        response = self._request(
            "POST",
            f"/sim/v1/tickets/{ticket_id}/responses",
            json={"body": body, "visibility": "customer"},
            headers={"Idempotency-Key": idempotency_key},
        )
        if response.status_code in {200, 201}:
            return _as_dict(response.json())
        if response.status_code == 504:
            raise AppError("support_timeout", "Simulated support API timed out after accepting the write.", 504)
        if response.status_code >= 500:
            raise AppError("support_unavailable", "Simulated support API failed while recording the response.", 503)
        raise AppError("support_rejected", "Simulated support API rejected the response.", 409)

    def get_action(self, idempotency_key: str) -> dict[str, Any] | None:
        response = self._request("GET", f"/sim/v1/actions/{idempotency_key}")
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise AppError("support_unavailable", "Unable to reconcile simulated action.", 503)
        return _as_dict(response.json())

    def list_actions(self) -> list[dict[str, Any]]:
        response = self._request("GET", "/sim/v1/actions")
        if response.status_code != 200:
            raise AppError("support_unavailable", "Unable to list simulated actions.", 503)
        return _as_items(response.json())
