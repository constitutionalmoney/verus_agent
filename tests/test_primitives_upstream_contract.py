"""
Contract checks for local verus-typescript-primitives updates.

These tests are intentionally lightweight string-level assertions against the
upstream TypeScript source tree cloned next to this repository.

They protect assumptions used by verus_agent docs/integration guidance:
- FQN-aware ContentMultiMap support for PartialIdentity workflows.
- ContentMultiMapRemove action support for action types 3 and 4.
- Optional requestID serialization in AuthenticationRequestDetails.
- GenericRequest transport and numeric ResponseURI constants.

If the upstream repository is not present in the workspace, tests are skipped.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
PRIMITIVES_ROOT = Path(
    os.getenv("VERUS_TYPESCRIPT_PRIMITIVES_ROOT", ROOT / "verus-typescript-primitives")
).resolve()


pytestmark = [
    pytest.mark.upstream_contract,
    pytest.mark.skipif(
        not PRIMITIVES_ROOT.exists(),
        reason="Local verus-typescript-primitives clone not found",
    ),
]


def _read(relpath: str) -> str:
    return (PRIMITIVES_ROOT / relpath).read_text(encoding="utf-8")


def test_contentmultimap_supports_fqn_and_partial_identity_flow() -> None:
    content = _read("src/pbaas/ContentMultiMap.ts")
    kv_map = _read("src/utils/KvMap.ts")

    assert "export class KvContent" in content
    assert "export class KvContent extends KvMap" in content
    assert "KvMap key collision" in kv_map
    assert "existing.toIAddress() === newIAddr" in kv_map
    assert "export class FqnContentMultiMap extends ContentMultiMap" in content
    assert "static fromJson(obj: { [key: string]: ContentMultiMapJsonValue }): FqnContentMultiMap" in content


def test_contentmultimapremove_supports_actions_3_and_4() -> None:
    content = _read("src/pbaas/ContentMultiMapRemove.ts")

    assert "static ACTION_REMOVE_ALL_KEY = new BN(3);" in content
    assert "static ACTION_CLEAR_MAP = new BN(4);" in content
    assert "entrykey?: string;" in content
    assert "valuehash?: string;" in content
    assert "if (!this.action.eq(ContentMultiMapRemove.ACTION_CLEAR_MAP))" in content


def test_auth_request_details_requestid_is_optional_in_json() -> None:
    content = _read("src/vdxf/classes/login/AuthenticationRequestDetails.ts")

    assert "hasRequestID()" in content
    assert "requestid: this.hasRequestID() ? this.requestID.toJson() : undefined" in content


def test_generic_transport_and_callback_wire_types() -> None:
    response_uri = _read("src/vdxf/classes/ResponseURI.ts")
    envelope = _read("src/vdxf/classes/envelope/GenericEnvelope.ts")
    request = _read("src/vdxf/classes/request/GenericRequest.ts")
    # Both QR creator forms use the reverse numbering for their UI options.
    assert "TYPE_POST = new BN(1, 10)" in response_uri
    assert "TYPE_REDIRECT = new BN(2, 10)" in response_uri
    assert "base64url.encode(this.toBuffer())" in envelope
    assert "toWalletDeeplinkUri()" in request and "toQrString()" in request


def test_connected_app_request_storage_and_outcomes() -> None:
    request = _read("src/vdxf/classes/appauthorization/AppAuthorizationRequestDetails.ts")
    response = _read("src/vdxf/classes/appauthorization/AppAuthorizationResponseDetails.ts")
    login = _read("src/vdxf/classes/login/AuthenticationRequestDetails.ts")
    channel = _read("src/vdxf/classes/appencryption/AppEncryptionRequestDetails.ts")
    envelope = _read("src/vdxf/classes/envelope/GenericEnvelope.ts")
    assert "FLAG_REQUIRES_SHARED_STORAGE = new BN(1)" in request
    assert "FLAG_CONTAINS_GIFT = new BN(2)" in request and "FLAG_CONTAINS_OFFERS = new BN(4)" in request
    assert all(outcome in response for outcome in ("SUCCESS = 0", "REJECTED = 1", "FAILED = 2"))
    assert "FLAG_RETURN_STORAGE_IDENTITIES = new BN(8)" in login
    assert "secondaryderivationid: this.hasSecondaryDerivationID()" in channel
    assert "getRawDataSha256(includeSig = false)" in envelope
