"""Synthetic builder checks. No daemon startup, private material or live requests."""

import base64
from dataclasses import replace
import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from verus_agent.agent import VerusBlockchainAgent
from verus_agent.cli_wrapper import CLIResult, VerusCLI, VerusError
from verus_agent.config import MIN_DAEMON_VERSION_STR, PROTOCOL_FACTS, VerusConfig
from verus_agent.currency_review import review_currency
from verus_agent.defi import VerusDeFiManager
from verus_agent.knowledge import get_knowledge
from verus_agent.mobile import VerusMobileHelper, review_request
from verus_agent.runtime_policy import ActivationStage
from verus_agent.storage import VerusStorageManager


def basket(**changes):
    return {
        "name": "Synthetic", "options": 33, "initialsupply": "10",
        "currencies": ["VRSCTEST", "Example"], "initialcontributions": ["3", "2"],
        **changes,
    }


def test_currency_masks_and_independent_fee_rounding():
    result = review_currency(basket(options=41, idregistrationfees="0.00000101"))
    assert result["errors"] == []
    assert result["flags"] == ["FRACTIONAL", "ID_REFERRALS", "TOKEN"]
    assert result["id_fee_units"] == {"full": 101, "referred": 80, "discount": 21, "per_level": 20}
    result = review_currency({"name": "Sample", "options": 32, "proofprotocol": 2, "idregistrationfees": "1"})
    assert result["proof"] == "PROOF_CHAINID"
    assert result["notarization"] == "AUTO"
    assert result["id_fee_units"]["referred"] == 100_000_000
    assert result["id_fee_units"]["per_level"] == 0
    assert review_currency({"name": "Sample", "options": 264})["flags"] == ["ID_REFERRALS", "PBAAS"]


@pytest.mark.parametrize("field,value", [
    ("options", 256 + 16384 + 32768), ("options", True), ("options", -1),
    ("idreferrallevels", -1), ("idreferrallevels", 6), ("idreferrallevels", 2.0),
    ("proofprotocol", 4), ("proofprotocol", False), ("notarizationprotocol", 0),
])
def test_invalid_protocol_fields(field, value):
    with pytest.raises(ValueError, match=field):
        review_currency(basket(**{field: value}))


@pytest.mark.parametrize("invalid", [
    {"options": 1}, {"options": 289}, {"options": 33 + 4096 + 8},
    {"currencies": ["VRSCTEST", "vrsctest"]}, {"currencies": ["Other", "Example"]},
    {"initialsupply": 0}, {"initialsupply": "NaN"}, {"initialsupply": 1e40},
    {"initialcontributions": [0, 1]}, {"initialcontributions": [1]},
    {"weights": [1, 20]}, {"weights": [0, 1]}, {"weights": [1]},
    {"weights": [1, "0.000000001"]}, {"weights": [True, 1]}, {"conversions": [1, 1]},
    {"minpreconversion": [2, 1], "maxpreconversion": [1, 2]},
    {"notaries": ["First", "Second"], "minnotariesconfirm": 1},
    {"idregistrationfees": -1},
    {"idregistrationfees": "1_0"}, {"initialsupply": "1e2"},
    {"currencies": ["VRSCTEST", "VRSC"]}, {"systemid": "vrsc"},
    {"prelaunchdiscount": 1}, {"prelaunchcarveout": -1},
    {"notarizationprotocol": 3, "notaries": ["One", "Two"], "minnotariesconfirm": 2},
])
def test_reject_invalid_reserve_drafts(invalid):
    assert review_currency(basket(**invalid))["errors"]


def test_20_reserves_is_a_structural_ceiling_only():
    names = ["VRSCTEST"] + [f"Sample{i}" for i in range(19)]
    at_limit = review_currency(basket(currencies=names, initialcontributions=[1] * 20))
    assert not at_limit["errors"] and "cleanup" in str(at_limit["notes"])
    assert review_currency(basket(currencies=names + ["More"], initialcontributions=[1] * 21))["errors"]
    assert not review_currency(basket(weights=[1, 19]))["errors"]


@pytest.mark.parametrize("changes", [
    {"options": 0}, {"options": 384}, {"proofprotocol": 2}, {"nodes": []},
    {"blocktime": 9}, {"blocktime": 121}, {"blocktime": 60.0},
    {"eras": []}, {"eras": [{}]}, {"eras": [{"reward": -1}]},
    {"eras": [{"reward": 0}] * 4}, {"eras": [{"reward": 10**13 + 1}]},
])
def test_pbaas_drafts(changes):
    chain = {"name": "Example", "options": 264, "eras": [{"reward": 0}],
             "blocktime": 10, "nodes": [{"networkaddress": "synthetic.invalid"}]}
    assert not review_currency(chain)["errors"]
    assert review_currency({**chain, **changes})["errors"]
    assert review_currency({"name": "Sample", "options": 0})["errors"]


@pytest.mark.asyncio
async def test_local_cli_forces_testnet_and_serializes_definition_once(monkeypatch):
    proc = MagicMock(returncode=0)
    proc.communicate = AsyncMock(return_value=(b"{}", b""))
    spawn = AsyncMock(return_value=proc)
    monkeypatch.setattr("asyncio.create_subprocess_exec", spawn)
    cli = VerusCLI(VerusConfig(verus_cli_path="synthetic-cli"))
    await cli._call_cli("getinfo", [])
    assert spawn.await_args.args == ("synthetic-cli", "-testnet", "getinfo")
    cli.call = AsyncMock(return_value=CLIResult(result={}))
    await cli.definecurrency(basket())
    cli.call.assert_awaited_once_with("definecurrency", [basket()])
    await cli._call_cli(*cli.call.await_args.args)
    assert spawn.await_args.args == ("synthetic-cli", "-testnet", "definecurrency", json.dumps(basket()))
    await cli._call_cli("getidentitycontent", ["Example@", 0, 0, False, 0, "iKey"])
    assert spawn.await_args.args[3:] == ("Example@", "0", "0", "false", "0", "iKey")


@pytest.mark.asyncio
async def test_http_read_params_keep_json_objects_and_arrays():
    cli = VerusCLI(VerusConfig())
    cli._backend = "api"
    cli._session = MagicMock()
    reply = cli._session.post.return_value.__aenter__.return_value
    reply.status = 200
    reply.text = AsyncMock(return_value='{"result":{}}')
    draft = {"currency": "VRSCTEST", "convertto": "Example", "amount": 1}
    await cli.estimateconversion(draft)
    assert cli._session.post.call_args.kwargs["json"]["params"] == [draft]
    await cli.z_getoperationstatus(["opid-example"])
    assert cli._session.post.call_args.kwargs["json"]["params"] == [["opid-example"]]
    cli.call = AsyncMock(return_value=CLIResult(result="opid-example"))
    await cli.sendcurrency("Synthetic", [draft])
    cli.call.assert_awaited_once_with("sendcurrency", ["Synthetic", [draft]])


@pytest.mark.asyncio
async def test_history_resolves_unbound_key_and_returns_only_one_requested_value():
    cli = VerusCLI(VerusConfig())
    entries = {"iKey": [{"": "eyJhIjoxfQ=="}], "iOther": ["ignored"]}
    cli.getvdxfid = AsyncMock(return_value={"vdxfid": "iKey", "indexid": "xOther"})
    cli.call = AsyncMock(return_value=CLIResult(result={"identity": {"contentmultimap": entries}}))
    storage = VerusStorageManager(cli)
    assert await storage.retrieve_data("Example@", "vrsc::sample.entry") == {"a": 1}
    cli.getvdxfid.assert_awaited_once_with("vrsc::sample.entry")
    cli.call.assert_awaited_once_with("getidentitycontent", ["Example@", 0, 0, False, 0, "iKey"])
    entries["iKey"].append("second")
    assert await storage.retrieve_data("Example@", "iKey") is None
    assert await storage.retrieve_data("Example@", "iMissing") is None
    cli.getvdxfid.return_value = {}
    assert await storage.retrieve_data("Example@", "vrsc::sample.entry") is None
    assert cli.call.await_count == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("reply", [{}, None, 1, {"estimatedcurrencyout": True},
                                   {"estimatedcurrencyout": -1}, {"estimatedcurrencyout": float("nan")},
                                   {"estimatedcurrencyout": float("inf")}])
async def test_invalid_quotes_do_not_become_zero_or_an_executable_price(reply):
    cli = VerusCLI(VerusConfig())
    cli.estimateconversion = AsyncMock(return_value=reply)
    with pytest.raises(VerusError, match="estimatedcurrencyout"):
        await VerusDeFiManager(cli).estimate_conversion("VRSCTEST", "Example", 1)


@pytest.mark.asyncio
@pytest.mark.parametrize("opid,identity,txid", [
    ("opid-example", "other", "ab" * 32), ("opid-example", "opid-example", "invalid"),
    ({"hextx": "aa"}, "other", "ab" * 32),
])
async def test_send_rejects_templates_mismatched_receipts_and_invalid_txids(opid, identity, txid):
    cli = VerusCLI(VerusConfig())
    cli.sendcurrency = AsyncMock(return_value=opid)
    cli.z_getoperationstatus = AsyncMock(return_value=[
        {"id": identity, "status": "success", "result": {"txid": txid}}
    ])
    receipt = await VerusDeFiManager(cli).send_currency(
        currency="VRSCTEST", amount=1, to_address="Synthetic", poll_interval=0, max_polls=1,
    )
    assert not receipt.success and not receipt.confirmed
    if not isinstance(opid, str):
        cli.z_getoperationstatus.assert_not_awaited()


def test_mobile_signed_credential_and_experimental_gates():
    details = ["AuthenticationRequest", "UserDataRequest"]
    options = dict(testnet=True, signed=True, credential_mode="CREDENTIAL/FULL_DATA", encrypted_response=True)
    result = review_request(details, **options)
    assert not result["errors"] and result["requires_experimental_deeplinks"]
    for key, value in (("credential_mode", "CREDENTIAL/PARTIAL_DATA"), ("encrypted_response", False),
                       ("testnet", False), ("signed", False)):
        assert review_request(details, **{**options, key: value})["errors"]
    assert not review_request(["DataPacketRequest"], signed=True, testnet=True,
                              packet_mode="FOR_USERS_SIGNATURE")["errors"]
    assert not review_request(["VerusPayInvoiceDetails"], testnet=True, signed=False)["errors"]
    assert review_request(["VerusPayInvoiceDetails"], testnet=True, signed=False, app_or_delegator=True)["errors"]


@pytest.mark.parametrize("details", [
    [], ["tx-signing-template"], ["AuthenticationRequest", "AuthenticationRequest"],
    ["IdentityUpdateRequest", "VerusPayInvoiceDetails"], ["VerusPayInvoiceDetails", "UserDataRequest"],
    ["AuthenticationRequest", "CreateWalletBackupDetails"], ["SpendableKeyDetails", "AuthenticationRequest"],
    ["ProvisionIdentityDetails"], ["AppEncryptionRequest"], ["AuthenticationRequest", "AppEncryptionRequest"],
    ["DataPacketRequest"],
])
def test_unsupported_request_plans(details):
    assert review_request(details, testnet=True, signed=True, packet_mode="FOR_TRANSMITTAL_TO_USER")["errors"]


def test_identity_expiry_window():
    def errors(height, expiry):
        return review_request(["IdentityUpdateRequest"], testnet=True, signed=True,
                              height=height, expiry_height=expiry)["errors"]
    assert not errors(10, 14)
    assert errors(10, 13) and errors(None, 14) and errors(10, 500_000_000)


def test_canonical_payload_and_complete_url_length():
    helper = VerusMobileHelper()
    payload = base64.urlsafe_b64encode(b"x" * 1526).decode().rstrip("=")
    link = helper.generate_generic_request_link(payload, ["IdentityUpdateRequest"])
    assert link.success and len(link.uri) == 2045
    assert link.data["requires_experimental_deeplinks"] and not link.data["payload_verified"]
    for malformed in [None, "", "x", "AB", "YQ==", "Y Q", "a+b/", "YQ?", link.uri, payload + "A"]:
        result = helper.generate_generic_request_link(malformed)
        assert not result.success and not result.uri
    for endpoint in ["https://user@example.invalid", "https://:443", "https://[", "https://example.invalid:bad",
                     "https://example.invalid#frag", "https://exam ple.invalid", None, [], 1]:
        assert not helper.generate_data_packet_request_link(payload, response_endpoint=endpoint).success

    helper.insecure_http_environment_enabled = True
    assert helper.validate_response_endpoint("http://example.invalid", allow_insecure_http="false")


@pytest.mark.asyncio
async def test_generic_task_rejects_undeclared_and_unsupported_details():
    agent = VerusBlockchainAgent(VerusConfig())
    agent.mobile_helper = VerusMobileHelper()
    for details in (None, [], ["AuthenticationRequest", "AppEncryptionRequest"], ["tx-signing-template"]):
        with pytest.raises(ValueError):
            await agent._handle_mobile_generic_request_link(compact_payload="YWJj", detail_types=details)
    result = await agent._handle_mobile_generic_request_link(
        compact_payload="YWJj", detail_types=["IdentityUpdateRequest"]
    )
    assert result["success"] and result["data"]["requires_experimental_deeplinks"]


@pytest.mark.asyncio
@pytest.mark.parametrize("capability,params,topic", [
    ("verus.currency.review", {"definition": basket()}, "currency"),
    ("verus.mobile.review_request", {"detail_types": ["IdentityUpdateRequest"], "testnet": True, "signed": True}, "qr"),
])
async def test_reviews_are_offline_and_follow_activation(capability, params, topic):
    agent = VerusBlockchainAgent(VerusConfig())
    agent._build_capability_handlers()
    assert agent.cli is None
    task = {"task_id": "synthetic-review", "capability": capability, "params": params}
    result = await agent.process_task(task)
    assert result.success and result.result["errors"] == []
    assert result.result["knowledge_topic"] == topic
    assert get_knowledge(topic)["as_of"] == {"currency": "2026-12-15", "qr": "2026-12-22"}[topic]
    allowlist = Path(__file__).resolve().parents[1] / "capability_allowlist.json"
    assert capability in json.loads(allowlist.read_text())["allowed_capabilities"]
    agent.activation_profile = replace(agent.activation_profile, stage=ActivationStage.DISABLED)
    assert not (await agent.process_task(task)).success
    assert agent.cli is None


def test_protocol_metadata_matches_release_record():
    guide = get_knowledge("protocol")["content"]
    assert MIN_DAEMON_VERSION_STR == "1.3.0-1" and MIN_DAEMON_VERSION_STR in guide
    assert PROTOCOL_FACTS["mining_algorithm"] == "VerusHash 2.3" and "VerusHash 2.3" in guide
    assert PROTOCOL_FACTS["recommended_daemon_version"] == "1.3.0-3"
    assert PROTOCOL_FACTS["mandatory_upgrade_utc"] == "2026-12-21T19:00:00Z"
    assert "2026-12-21 19:00 UTC" in guide
    for revision in ("v1.3.0-2", "v1.3.0-3"):
        for repo, suffix in (("VerusCoin", ""), ("Verus-Desktop", ""), ("Verus-Desktop", "-testnet")):
            assert f"https://github.com/VerusCoin/{repo}/releases/tag/{revision}{suffix})" in guide
