"""End-to-end storyboard for the sample Northstar campaign."""

import json
from pathlib import Path

EXPECTED = json.loads(
    (Path(__file__).parents[1] / "fixtures" / "expected_us_storyboard.json").read_text(encoding="utf-8")
)


def test_sample_campaign_storyboard(client, api_headers, us_campaign):
    response = client.post("/campaigns", json=us_campaign, headers=api_headers)
    assert response.status_code == 200
    stages = response.json()["stages"]

    assert stages["discovery"]["selected_inventory_id"] == EXPECTED["selected_inventory_id"]
    assert stages["negotiation"]["status"] == EXPECTED["negotiation_status"]
    assert stages["negotiation"]["agreed_cpm"] == EXPECTED["agreed_cpm"]
    assert stages["creative"]["status"] == EXPECTED["creative_status"]
    assert EXPECTED["retrieved_doc"] in stages["creative"]["retrieved_docs"]
    assert "Northstar Outdoors" in stages["creative"]["variants"][0]["headline"]
    assert stages["decision"]["decision"] == EXPECTED["decision"]
    assert stages["decision"]["reason_codes"] == EXPECTED["reason_codes"]
    assert stages["decision"]["inventory_id"] == EXPECTED["selected_inventory_id"]


def test_german_campaign_changes_every_downstream_stage(client, api_headers, us_campaign, de_campaign):
    us = client.post("/campaigns", json=us_campaign, headers=api_headers).json()["stages"]
    de = client.post("/campaigns", json=de_campaign, headers=api_headers).json()["stages"]

    assert us["discovery"]["selected_inventory_id"] != de["discovery"]["selected_inventory_id"]
    assert de["discovery"]["selected_inventory_id"] == "inv-ctv-trail-de"
    assert us["negotiation"]["agreed_cpm"] != de["negotiation"]["agreed_cpm"]
    assert de["negotiation"]["agreed_cpm"] == 17.6
    assert "Alpenpfad" in de["creative"]["variants"][0]["body"]
    assert us["creative"]["prompt_fingerprint"] != de["creative"]["prompt_fingerprint"]
    assert de["decision"]["inventory_id"] == "inv-ctv-trail-de"
    assert de["decision"]["decision"] == "serve"


def test_low_budget_storyboard_suppresses(client, api_headers, low_budget_campaign):
    stages = client.post("/campaigns", json=low_budget_campaign, headers=api_headers).json()["stages"]
    assert stages["discovery"]["selected_inventory_id"] == "inv-ctv-trail-us"
    assert stages["negotiation"]["status"] == "rejected"
    assert stages["creative"]["status"] == "skipped"
    assert stages["decision"]["decision"] == "suppress"
    assert "NO_ACCEPTED_DEAL" in stages["decision"]["reason_codes"]
