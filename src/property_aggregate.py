"""Typed property aggregation with source collection and queued records."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any


BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    """A business response from Infrai that the caller must handle."""

    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected ({code})")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str, base_url: str = BASE_URL):
        self.key = key
        self.base_url = base_url.rstrip("/")

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        request = urllib.request.Request(
            self.base_url + path,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        for attempt in range(3):
            retry_after = None
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    payload = json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as error:
                status = error.code
                retry_after = error.headers.get("Retry-After")
                payload = json.loads(error.read().decode("utf-8"))
            except urllib.error.URLError:
                raise
            if not payload.get("ok"):
                error = payload.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status != 429:
                return payload
            delay = float(retry_after) if retry_after else 2**attempt
            time.sleep(delay)
        raise InfraiError("RETRY_EXHAUSTED", {"status": 429}, 429)

    def scrape(self, url: str) -> dict[str, Any]:
        return self._post("/v1/web/scrape", {"url": url, "format": "markdown"})

    def publish(self, queue: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._post("/v1/queue/publish", {"queue": queue, "payload": payload})


@dataclass(frozen=True)
class PropertyListing:
    listing_id: str
    address: str
    monthly_rent: int
    source_url: str
    has_open_maintenance: bool = False
    tenant_document: str | None = None
    inspection_due: str | None = None


@dataclass(frozen=True)
class MaintenanceRequest:
    listing_id: str
    address: str
    priority: str


@dataclass(frozen=True)
class TenantDocument:
    listing_id: str
    document_name: str


@dataclass(frozen=True)
class InspectionReminder:
    listing_id: str
    due_date: str


def records_for(listing: PropertyListing) -> dict[str, list[dict[str, Any]]]:
    maintenance = []
    documents = []
    inspections = []
    if listing.has_open_maintenance:
        maintenance.append(asdict(MaintenanceRequest(listing.listing_id, listing.address, "high")))
    if listing.tenant_document:
        documents.append(asdict(TenantDocument(listing.listing_id, listing.tenant_document)))
    if listing.inspection_due:
        inspections.append(asdict(InspectionReminder(listing.listing_id, listing.inspection_due)))
    return {"maintenance_requests": maintenance, "tenant_documents": documents, "inspection_reminders": inspections}


def aggregate(client: InfraiClient, urls: list[str], queue: str) -> dict[str, Any]:
    listings: list[dict[str, Any]] = []
    for url in urls:
        result = client.scrape(url)
        for item in result["data"]["listings"]:
            listing = PropertyListing(source_url=url, **item)
            records = records_for(listing)
            message = {"listing": asdict(listing), "records": records}
            client.publish(queue, message)
            listings.append(message)
    return {"listing_count": len(listings), "listings": listings}


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    client = InfraiClient(key)
    urls = ["https://example.com/property-source-a", "https://example.com/property-source-b"]
    print(json.dumps(aggregate(client, urls, "property-listings"), indent=2))


if __name__ == "__main__":
    main()
