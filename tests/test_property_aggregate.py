from src.property_aggregate import PropertyListing, records_for


def test_listing_state_becomes_typed_operational_records():
    listing = PropertyListing(
        listing_id="oak-17",
        address="17 Oak Street",
        monthly_rent=2200,
        source_url="https://example.com/oak-17",
        has_open_maintenance=True,
        tenant_document="lease.pdf",
        inspection_due="2026-11-15",
    )

    assert records_for(listing) == {
        "maintenance_requests": [{"listing_id": "oak-17", "address": "17 Oak Street", "priority": "high"}],
        "tenant_documents": [{"listing_id": "oak-17", "document_name": "lease.pdf"}],
        "inspection_reminders": [{"listing_id": "oak-17", "due_date": "2026-11-15"}],
    }
