"""HTTP contract for health and campaigns."""


def test_health_is_public(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["gemini_mode"] == "mock"
    assert body["store"] == "memory"
    assert body["auth_required"] is True
    assert body["pubsub_enabled"] is False


def test_campaign_requires_api_key(client, us_campaign):
    response = client.post("/campaigns", json=us_campaign)
    assert response.status_code == 401


def test_create_and_read_campaign(client, api_headers, us_campaign):
    created = client.post(
        "/campaigns",
        json=us_campaign,
        headers={**api_headers, "X-Request-Id": "trace-sample"},
    )
    assert created.status_code == 200
    body = created.json()
    assert body["trace_id"] == "trace-sample"
    assert body["stages"]["discovery"]["selected_inventory_id"] == "inv-ctv-trail-us"
    assert body["stages"]["negotiation"]["status"] == "accepted"
    assert body["stages"]["creative"]["status"] == "generated"
    assert body["stages"]["decision"]["decision"] == "serve"
    assert [event["stage"] for event in body["events"]] == [
        "workflow",
        "discovery",
        "negotiation",
        "creative",
        "decision",
    ]

    fetched = client.get(f"/campaigns/{body['id']}", headers=api_headers)
    assert fetched.status_code == 200
    assert fetched.json()["id"] == body["id"]


def test_unknown_campaign_is_404(client, api_headers):
    response = client.get("/campaigns/missing", headers=api_headers)
    assert response.status_code == 404
