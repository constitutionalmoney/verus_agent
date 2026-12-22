"""Offline knowledge retrieval and dispatch: no daemon, wallet or live service."""

from dataclasses import replace
import json
from unittest.mock import AsyncMock

import pytest

from verus_agent import run_verus_agent_task as runner
from verus_agent.agent import VerusAgentState, VerusBlockchainAgent
from verus_agent.cli_wrapper import VerusCLI
from verus_agent.config import REFERENCE_LIBRARIES, VerusConfig
from verus_agent.knowledge import KNOWLEDGE_TOPICS, get_knowledge
from verus_agent.mobile import VerusMobileHelper, review_request


@pytest.mark.parametrize("topic", KNOWLEDGE_TOPICS)
def test_bundled_topics_are_readable(topic):
    result = get_knowledge(topic)
    assert result["content"].startswith("# ")
    assert "https://" in result["content"] or topic == "index"


@pytest.mark.parametrize("topic", ["../LOCAL_OPERATOR.md", "mobile/../../config.py", "https://example.invalid", "", None])
def test_reader_rejects_paths_urls_and_unknown_topics(topic):
    with pytest.raises(ValueError, match="Unknown knowledge topic"):
        get_knowledge(topic)


def test_release_channels_are_distinct_and_links_use_current_release():
    helper = VerusMobileHelper()
    release = helper.get_mobile_capabilities()["release"]
    assert release["current"] == release["android_apk"] == "v1.1.1-1"
    assert release["store_current"] == "v1.1.0-21"
    assert release["android_store_version"] == "1.1.0-21"
    assert release["ios_marketing_version"] == "1.1.0"
    assert release["ios_testflight"] == "v1.1.1-1"
    assert get_knowledge("mobile")["as_of"] == release["verified_at"] == "2026-12-22"
    assert release["source"].endswith("/" + release["current"])
    assert release["published_at"] == "2026-12-18"
    previous = get_knowledge("mobile_v1_1_1")
    assert previous["as_of"] == release["store_snapshot_at"] == "2026-11-15"
    assert previous["content"].splitlines()[0] == "# Verus Mobile v1.1.1"
    store = get_knowledge("mobile_store")
    assert store["as_of"] == "2026-10-15"
    assert store["content"].splitlines()[0] == "# Verus Mobile v1.1.0-21"
    assert helper.get_mobile_capabilities()["knowledge"]["path"] == get_knowledge("mobile")["path"]
    assert helper.generate_generic_request_link("c3ludGhldGlj").data["wallet_release"] == release["current"]


@pytest.mark.asyncio
async def test_knowledge_dispatch_needs_no_wallet_or_daemon_initialization():
    agent = VerusBlockchainAgent(VerusConfig())
    result = await agent.process_task({
        "task_id": "synthetic-knowledge-read",
        "capability": "verus.knowledge.get",
        "params": {"topic": "mobile"},
    })
    assert result.success is True
    assert result.result["content"].splitlines()[0] == "# Verus Mobile v1.1.1-1"
    assert agent.state == VerusAgentState.INITIALIZING
    assert "verus.identity.get" not in agent.get_status()["capabilities"]
    with pytest.raises(RuntimeError, match="Cannot start"):
        await agent.start()


@pytest.mark.asyncio
async def test_knowledge_dispatch_respects_disabled_activation():
    from verus_agent.runtime_policy import ActivationProfile, ActivationStage

    agent = VerusBlockchainAgent(VerusConfig())
    agent.activation_profile = replace(ActivationProfile.safe_default(), stage=ActivationStage.DISABLED)
    result = await agent.process_task({
        "task_id": "synthetic-disabled-read",
        "capability": "verus.knowledge.get",
        "params": {"topic": "index"},
    })
    assert result.success is False
    assert "disabled" in result.error
    assert agent.state == VerusAgentState.INITIALIZING


CONNECT = ["AuthenticationRequest", "AppAuthorizationRequest"]
CHANNEL = CONNECT + ["AppEncryptionRequest"]
SCOPED = dict(
    testnet=True, signed=True, app_or_delegator=True, encrypted_response=True,
    request_ids_match=True, created_at=100, now=110, expiry_time=700,
)


@pytest.mark.asyncio
async def test_offline_discovery_and_connection_review():
    agent = VerusBlockchainAgent(VerusConfig())
    result = await agent.process_task({
        "task_id": "offline-wallet-info", "capability": "verus.mobile.capabilities", "params": {},
    })
    assert result.success
    caps = result.result
    assert "agent_identity" not in caps["runtime"]
    assert caps["connected_apps"]["required_details"] == CONNECT
    assert "AppAuthorizationRequest" in caps["deeplinks"]["local_task_activation_blocked_for"]
    for key in ("architecture", "example", "topic"):
        page = get_knowledge(caps["knowledge"][key])
        assert page["as_of"] == "2026-12-22" and page["path"].split("/")[-1] in get_knowledge()["content"]
    result = await agent.process_task({
        "task_id": "offline-connection-plan", "capability": "verus.mobile.review_request",
        "params": dict(SCOPED, detail_types=CHANNEL, requires_shared_storage=True, salt_bytes=32,
                       app_encryption_recipient=True, same_encryption_recipient=True),
    })
    assert result.success and result.result["review_only"] and not result.result["errors"]
    assert result.result["knowledge_topic"] == "mobile"
    assert result.result["requires_experimental_deeplinks"]
    assert agent.cli is None and agent.mobile_helper is None


@pytest.mark.parametrize("capability,params", [
    ("verus.knowledge.get", {"topic": "dream"}),
    ("verus.mobile.capabilities", {}),
    ("verus.mobile.review_request", dict(SCOPED, detail_types=CONNECT, salt_bytes=32)),
    ("verus.currency.review", {"definition": {"name": "Sample", "options": 32}}),
])
def test_public_task_runner_stays_offline(monkeypatch, capsys, capability, params):
    initialize = AsyncMock(side_effect=AssertionError("Unexpected daemon startup"))
    monkeypatch.setattr(VerusBlockchainAgent, "initialize", initialize)
    monkeypatch.setattr("sys.argv", [
        "verus-agent", "task", "--task-id", "offline-check", "--capability", capability,
        "--params-json", json.dumps(params),
    ])
    assert runner.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] and payload["result"] and not payload["result"].get("errors")
    initialize.assert_not_awaited()


def test_live_task_runner_still_requires_startup(monkeypatch):
    initialize = AsyncMock(side_effect=RuntimeError("Mock startup blocked"))
    monkeypatch.setattr(VerusBlockchainAgent, "initialize", initialize)
    monkeypatch.setattr("sys.argv", [
        "verus-agent", "task", "--task-id", "synthetic-read", "--capability", "verus.identity.get",
    ])
    with pytest.raises(RuntimeError, match="Mock startup blocked"):
        runner.main()
    initialize.assert_awaited_once()


@pytest.mark.asyncio
async def test_offline_review_cannot_clear_failed_startup(monkeypatch):
    monkeypatch.setattr(VerusCLI, "initialize", AsyncMock(side_effect=RuntimeError("Mock startup failed")))
    agent = VerusBlockchainAgent(VerusConfig())
    with pytest.raises(RuntimeError, match="Mock startup failed"):
        await agent.initialize()
    assert (await agent.process_task({"capability": "verus.mobile.capabilities"})).success
    assert agent.state == VerusAgentState.ERROR
    await agent.shutdown()


def test_current_sdk_pins_match_bundled_guide():
    guide = get_knowledge("sdk")["content"]
    for key in ("verusid_ts_client", "verusd_rpc_ts_client", "verus_typescript_primitives"):
        library = REFERENCE_LIBRARIES[key]
        assert library["mobile_v1_1_1_1_pin"] == library["verified_commit"]
        assert library["mobile_v1_1_1_1_pin"] in guide
        assert library["mobile_v1_1_1_pin"] != library["mobile_v1_1_1_1_pin"]


def test_authorization_only_and_separate_storage_discovery():
    plan = review_request(CONNECT, **SCOPED, salt_bytes=32, request_bytes=1526,
                          gift_bytes=100, gift_bip39=True, requires_shared_storage=True)
    assert not plan["errors"] and plan["requires_experimental_deeplinks"]
    options = dict(SCOPED, return_storage_identities=True)
    login = review_request(["AuthenticationRequest"], **options)
    assert not login["errors"] and login["requires_experimental_deeplinks"]
    assert not review_request(["AuthenticationRequest"], **options, salt_bytes=32)["errors"]
    for change in ({"encrypted_response": False}, {"requires_shared_storage": True},
                   {"app_or_delegator": False}, {"request_ids_match": False}, {"now": 700},
                   {"request_bytes": 1527}, {"request_bytes": False}):
        assert review_request(["AuthenticationRequest"], **{**options, **change})["errors"]


def test_delegated_login_expiry_without_storage_discovery():
    login = ["AuthenticationRequest"]
    assert not review_request(login, **SCOPED)["errors"]
    assert not review_request(login, signed=True, testnet=True)["errors"]
    for change in ({"expiry_time": 110}, {"expiry_time": None}, {"now": True},
                   {"now": 701}, {"created_at": 111}, {"salt_bytes": -1}):
        assert review_request(login, **{**SCOPED, **change})["errors"]
    assert review_request(login, signed=True, testnet=True, expiry_time=110, now=110)["errors"]


@pytest.mark.parametrize("details", [
    CONNECT[1:], CONNECT[::-1], CONNECT * 2, ["CreateWalletBackupDetails"] + CONNECT,
    CONNECT + ["SpendableKeyDetails"], CONNECT + ["IdentityUpdateRequest"],
    CONNECT + ["VerusPayInvoiceDetails"], CHANNEL, CHANNEL + ["AppEncryptionRequest"],
])
def test_incomplete_channel_or_wrong_bootstrap_shape(details):
    assert review_request(details, **SCOPED, salt_bytes=32)["errors"]


@pytest.mark.parametrize("change", [
    {"signed": False}, {"testnet": False}, {"app_or_delegator": False}, {"encrypted_response": False},
    {"return_storage_identities": True}, {"request_ids_match": False}, {"salt_bytes": None},
    {"salt_bytes": 31}, {"salt_bytes": 32.0}, {"expiry_time": 110}, {"created_at": 111},
    {"now": True}, {"expiry_time": 2**53}, {"same_encryption_recipient": False},
    {"app_encryption_recipient": False}, {"gift_bytes": 80}, {"gift_bip39": True},
    {"gift_bytes": 32769, "gift_bip39": True}, {"gift_bytes": 1527, "gift_bip39": True},
    {"request_bytes": 100, "gift_bytes": 100, "gift_bip39": True},
    {"request_bytes": 65537}, {"request_bytes": 1527},
])
def test_unsafe_connection_declarations(change):
    options = dict(SCOPED, salt_bytes=32, app_encryption_recipient=True, same_encryption_recipient=True)
    assert review_request(CHANNEL, **{**options, **change})["errors"]


@pytest.mark.asyncio
async def test_connection_plans_do_not_enable_links():
    agent = VerusBlockchainAgent(VerusConfig())
    agent.mobile_helper = VerusMobileHelper()
    for details in (CONNECT, CHANNEL):
        link = agent.mobile_helper.generate_generic_request_link("YWJj", details)
        assert not link.success and not link.uri
        with pytest.raises(ValueError, match="blocked"):
            await agent._handle_mobile_generic_request_link(compact_payload="YWJj", detail_types=details)
    login = dict(compact_payload="YWJj", detail_types=["AuthenticationRequest"])
    with pytest.raises(ValueError, match="review-only"):
        await agent._handle_mobile_generic_request_link(**login, requires_shared_storage=True)
    with pytest.raises(ValueError, match="scoped login"):
        await agent._handle_mobile_generic_request_link(**login, return_storage_identities=True)
    with pytest.raises(ValueError, match="booleans"):
        await agent._handle_mobile_generic_request_link(**login, app_or_delegator="false")
    link = await agent._handle_mobile_generic_request_link(
        **login, app_or_delegator=True, return_storage_identities=True
    )
    assert link["data"]["requires_experimental_deeplinks"] and not link["data"]["payload_verified"]
