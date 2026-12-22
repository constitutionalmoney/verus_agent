"""Offline Testnet mobile link helpers and capability metadata.

See knowledge/MOBILE_V1.1.1-1.md for the December tester release and
knowledge/MOBILE_V1.1.0-21.md for the separate October store snapshot.

GenericRequest methods wrap an already serialized Base64URL payload. Use the
pinned TypeScript primitives to construct typed ordinal details and the ID
client for separately authorized application signing. Arbitrary JSON encoded
as Base64 is not a valid GenericRequest. These helpers do not parse or sign
binary protocol objects, render QR images, hold keys, or approve wallet actions.
Legacy login/payment and application-specific marketplace scaffolds remain
separate and are not evidence of current wallet interoperability.

Identity Update, User Data, Data Packet, App Authorization and App Encryption
require experimental deeplinks. App Authorization and App Encryption remain
blocked from local task activation. Mobile v1.1.1 validates invoice tags and rejects
Sapling invoice destinations.

No helper result proves payment, gift-card funding/claim, identity ownership,
transaction confirmation or user consent. Runtime activation policy remains
separate. Never log or publish gift-card links, secret material or user data.
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import secrets
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from urllib.parse import quote, urlencode, urlparse

from verus_agent.config import APP_NAMESPACE, VERUS_MOBILE_WALLET_CAPABILITIES, app_vdxf_key



# ---------------------------------------------------------------------------
# VDXF / namespace constants
# ---------------------------------------------------------------------------
VDXF_LOGIN_CONSENT = "vrsc::system.identity.loginconsent.request"
VDXF_AGENT_PRODUCT = app_vdxf_key("product.name")

# Verus Mobile deep-link scheme
VRSC_URI_SCHEME = "vrsc"
GENERIC_REQUEST_URI_PREFIX = "verus://1/"
_DEEPLINKS = VERUS_MOBILE_WALLET_CAPABILITIES["deeplinks"]
_EXPERIMENTAL = frozenset(_DEEPLINKS["experimental_setting_required_for"])
_APP_AUTH = "AppAuthorizationRequest"
_CONNECT = VERUS_MOBILE_WALLET_CAPABILITIES["connected_apps"]
_DETAILS = _EXPERIMENTAL | {
    "AuthenticationRequest", "VerusPayInvoiceDetails", "CreateWalletBackupDetails",
    "ProvisionIdentityDetails", "SpendableKeyDetails",
}
_OPTIONALLY_SIGNED = {"VerusPayInvoiceDetails", "CreateWalletBackupDetails", "SpendableKeyDetails"}


def _detail_errors(details: list[str]) -> list[str]:
    """Check declared detail order against Mobile's pinned ID client."""
    if not isinstance(details, list) or not details or not all(
        isinstance(d, str) and d in _DETAILS for d in details
    ):
        return ["Declare supported Mobile details. Custom transaction templates are unsupported."]
    if _APP_AUTH in details:
        required = _CONNECT["required_details"]
        if details not in (required, required + [_CONNECT["optional_last_detail"]]):
            return ["Use only AuthenticationRequest, AppAuthorizationRequest and optional final AppEncryptionRequest."]
        return []
    errors = []
    backup = "CreateWalletBackupDetails"
    auth = "AuthenticationRequest"
    for kind in (backup, auth, "ProvisionIdentityDetails", "AppEncryptionRequest"):
        if details.count(kind) > 1:
            errors.append(f"Only one {kind} is permitted.")
    if backup in details and details[0] != backup:
        errors.append("Wallet backup must be first.")
    if auth in details and details.index(auth) != int(details[0] == backup):
        errors.append("Authentication must be first or immediately after wallet backup.")
    for kind in ("ProvisionIdentityDetails", "AppEncryptionRequest"):
        if kind in details and (auth not in details or details.index(auth) > details.index(kind)):
            errors.append(f"{kind} requires earlier authentication.")
    actions = [d for d in details if d in ("VerusPayInvoiceDetails", "IdentityUpdateRequest")]
    if actions and (len(actions) != 1 or actions[0] != details[-1]):
        errors.append("Choose at most one invoice or identity update and put it last.")
    return errors


def review_request(
    detail_types: list[str], *, testnet: bool, signed: bool, app_or_delegator: bool = False,
    credential_mode: str = "", encrypted_response: bool = False, packet_mode: str = "",
    app_encryption_recipient: bool = False, height: int | None = None,
    expiry_height: int | None = None, return_storage_identities: bool = False,
    requires_shared_storage: bool = False, request_ids_match: bool = False,
    created_at: int | None = None, expiry_time: int | None = None, now: int | None = None,
    salt_bytes: int | None = None, same_encryption_recipient: bool = False,
    request_bytes: int | None = None, gift_bytes: int | None = None, gift_bip39: bool = False,
) -> dict[str, Any]:
    """Review declarations only. Never accept payloads, private data or keys here."""
    errors = _detail_errors(detail_types)
    if not isinstance(detail_types, list) or not all(isinstance(d, str) for d in detail_types):
        raise ValueError("detail_types must be a list of names")
    if any(type(v) is not bool for v in (
        testnet, signed, app_or_delegator, encrypted_response, app_encryption_recipient,
        return_storage_identities, requires_shared_storage, request_ids_match,
        same_encryption_recipient, gift_bip39,
    )):
        raise ValueError("Request flags must be booleans")
    if not testnet:
        errors.append("Use VRSCTEST consistently in the envelope, signer and details.")
    kinds = set(detail_types)
    bootstrap = _APP_AUTH in kinds
    connected = bootstrap or return_storage_identities
    if not signed and (app_or_delegator or kinds - _OPTIONALLY_SIGNED):
        errors.append("The envelope must be signed.")
    if return_storage_identities and detail_types != ["AuthenticationRequest"]:
        errors.append("Discover storage separately with just AuthenticationRequest.")
    if connected and not (app_or_delegator and encrypted_response and request_ids_match):
        errors.append("Declare app/delegate scope, encrypted reply and matching request IDs.")
    # A delegated login needs an unexpired authentication detail even when it
    # requests no storage. Only bootstrap and discovery require creation time.
    if connected or ("AuthenticationRequest" in kinds and (app_or_delegator or expiry_time is not None)):
        if not (type(now) is int and type(expiry_time) is int and 0 <= now < expiry_time < 2**53):
            errors.append("Require Unix seconds with admission strictly before authentication expiry.")
        if (connected or created_at is not None) and not (
            type(created_at) is int and type(now) is int and 0 <= created_at <= now
        ):
            errors.append("Require a creation time no later than admission.")
    if request_bytes is not None:
        if type(request_bytes) is not int or request_bytes <= 0:
            errors.append("Declare the serialized request size as a positive integer.")
        elif bootstrap and request_bytes > 65536:
            errors.append("Authorization requests must fit in 64 KiB.")
        elif not _fits_deeplink(request_bytes):
            errors.append("The encoded request would exceed the Mobile URI limit.")
    if bootstrap:
        if type(salt_bytes) is not int or salt_bytes != 32:
            errors.append("Use a fresh 32-byte authorization salt.")
        if gift_bytes is not None or gift_bip39:
            if not (gift_bip39 and type(gift_bytes) is int and 0 < gift_bytes <= 32768):
                errors.append("Declare a nested BIP39 gift of at most 32 KiB.")
            elif type(request_bytes) is int and gift_bytes >= request_bytes:
                errors.append("The complete request must be larger than its nested gift.")
            elif not _fits_deeplink(gift_bytes):
                errors.append("The gift alone would exceed the Mobile URI limit.")
    else:
        if requires_shared_storage or gift_bytes is not None or gift_bip39:
            errors.append("Use AppAuthorizationRequest for these setup fields.")
        if salt_bytes is not None and not (type(salt_bytes) is int and salt_bytes >= 0):
            errors.append("Declare the envelope salt length as a nonnegative integer.")
    if "UserDataRequest" in kinds:
        if credential_mode != "CREDENTIAL/FULL_DATA":
            errors.append("Mobile requires CREDENTIAL/FULL_DATA. Never expand a partial request.")
        if not encrypted_response:
            errors.append("User Data requires envelope encryptResponseToAddress.")
    if "DataPacketRequest" in kinds and packet_mode != "FOR_USERS_SIGNATURE":
        errors.append("Request a user signature. Packet transmittal is unsupported.")
    if "AppEncryptionRequest" in kinds:
        if not app_encryption_recipient:
            errors.append("App Encryption requires detail encryptResponseToAddress.")
        if bootstrap:
            if not same_encryption_recipient:
                errors.append("The channel and envelope encryption recipients must match byte for byte.")
        else:
            errors.append("App Encryption task activation remains blocked by agent policy.")
    elif same_encryption_recipient or (connected and app_encryption_recipient):
        errors.append("Only declare channel recipients with AppEncryptionRequest.")
    if "IdentityUpdateRequest" in kinds and expiry_height is not None:
        if not (type(height) is int and type(expiry_height) is int
                and 0 <= height and height + 4 <= expiry_height < 500_000_000):
            errors.append("Identity expiry needs a verified height and at least four blocks remaining.")
    return {
        "errors": errors,
        "requires_experimental_deeplinks": bool(kinds & _EXPERIMENTAL) or return_storage_identities or app_or_delegator,
        "review_only": True,
        "wallet_release": VERUS_MOBILE_WALLET_CAPABILITIES["release"]["current"],
        "scope": "Declared plan only. No payload, signature, wallet approval or chain state verified.",
        "knowledge_topic": "mobile" if connected else "qr",
    }


def _fits_deeplink(byte_count: int) -> bool:
    """Length of the URI prefix plus unpadded Base64URL, without encoding any data."""
    length = len(GENERIC_REQUEST_URI_PREFIX) + (byte_count * 4 + 2) // 3
    return length < _DEEPLINKS["mobile_url_length_must_be_less_than"]


def _payload_error(payload: str) -> str:
    if not isinstance(payload, str) or not payload:
        return "compact_payload is required"
    if len(GENERIC_REQUEST_URI_PREFIX) + len(payload) >= _DEEPLINKS["mobile_url_length_must_be_less_than"]:
        return "The complete Mobile deeplink must be shorter than 2046 characters"
    try:
        raw = base64.b64decode(payload + "=" * (-len(payload) % 4), altchars=b"-_", validate=True)
        if base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii") == payload:
            return ""
    except (ValueError, binascii.Error):
        pass
    return "compact_payload must be canonical unpadded Base64URL, without a URI prefix"


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

class PaymentNetwork(str, Enum):
    """Verus payment networks."""
    VRSCTEST = "vrsctest"


@dataclass
class PaymentURI:
    """A VerusPay-compatible payment URI."""
    address: str
    amount: Optional[float] = None
    currency: str = "VRSCTEST"
    label: str = ""
    message: str = ""
    memo: str = ""
    uri: str = ""
    qr_data: str = ""


@dataclass
class LoginConsentData:
    """LoginConsentRequest payload for QR / deep-link auth."""
    challenge_id: str
    agent_identity: str
    redirect_uri: str = ""
    requested_access: List[str] = field(default_factory=list)
    expires_at: int = 0  # Unix timestamp
    payload: Dict[str, Any] = field(default_factory=dict)
    qr_data: str = ""


@dataclass
class MobileLinkResult:
    """Result of a mobile link generation operation."""
    operation: str
    success: bool
    uri: str = ""
    qr_data: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    error: str = ""


# ---------------------------------------------------------------------------
# VerusMobileHelper — stateless helper class
# ---------------------------------------------------------------------------

class VerusMobileHelper:
    """
    Generates VerusPay URIs, LoginConsentRequest payloads, and deep links.

    This is a stateless helper — it does not require CLI or daemon access.
    All methods are synchronous and produce URI/QR strings that can be
    rendered or transmitted to mobile wallets.

    Parameters
    ----------
    network : PaymentNetwork
        Target network. This repository accepts VRSCTEST only.
    agent_identity : str
        The agent's VerusID (used as recipient in payment URIs).
    """

    def __init__(
        self,
        network: PaymentNetwork = PaymentNetwork.VRSCTEST,
        agent_identity: str = "",
    ):
        if network != PaymentNetwork.VRSCTEST:
            raise ValueError("Verus Mobile helpers are Testnet-only")
        self.network = network
        self.agent_identity = agent_identity
        self.runtime_environment = os.getenv(
            "VERUS_RUNTIME_ENVIRONMENT", "development"
        ).strip().lower()
        self.insecure_http_environment_enabled = (
            os.getenv("VERUS_MOBILE_ALLOW_INSECURE_HTTP", "false").lower()
            in ("true", "1", "yes")
            and self.runtime_environment in {"development", "local", "test"}
        )
        self.enabled = os.getenv(
            "VERUS_MOBILE_ENABLED", ""
        ).lower() in ("true", "1", "yes")

    # ------------------------------------------------------------------
    # VerusPay URI Generation
    # ------------------------------------------------------------------

    def generate_payment_uri(
        self,
        destination: str = "",
        amount: Optional[float] = None,
        currency: str = "VRSCTEST",
        label: str = "",
        message: str = "",
        memo: str = "",
    ) -> PaymentURI:
        """
        Generate a VerusPay-compatible payment URI.

        Follows the ``vrsc:`` URI scheme (BIP-21 style):
            ``vrsc:<address>?amount=<n>&currency=<c>&label=<l>&message=<m>``

        VerusIDs are valid as destinations (e.g., ``MyAgent@``).

        Parameters
        ----------
        destination : str
            Receiving address or VerusID. Defaults to ``self.agent_identity``.
        amount : float, optional
            Payment amount in the specified currency.
        currency : str
            Currency code (default "VRSCTEST").
        label : str
            Short description shown in wallet.
        message : str
            Longer freeform message for the recipient.
        memo : str
            On-chain memo / OP_RETURN data.
        """
        dest = destination or self.agent_identity
        if not dest:
            return PaymentURI(address="", uri="", qr_data="")
        if currency.upper() == "VRSC":
            raise ValueError("VRSC Mainnet payment requests are disabled; use VRSCTEST")

        params: Dict[str, str] = {}
        if amount is not None:
            params["amount"] = f"{amount:.8f}"
        if currency and currency != "VRSCTEST":
            params["currency"] = currency
        if label:
            params["label"] = label
        if message:
            params["message"] = message
        if memo:
            params["memo"] = memo

        uri = f"{VRSC_URI_SCHEME}:{quote(dest)}"
        if params:
            uri += "?" + urlencode(params)

        result = PaymentURI(
            address=dest,
            amount=amount,
            currency=currency,
            label=label,
            message=message,
            memo=memo,
            uri=uri,
            qr_data=uri,
        )

        return result

    # ------------------------------------------------------------------
    # LoginConsentRequest (Passwordless Wallet Auth)
    # ------------------------------------------------------------------

    def generate_login_consent(
        self,
        agent_identity: str = "",
        redirect_uri: str = "",
        requested_access: Optional[List[str]] = None,
        expires_seconds: int = 300,
        custom_fields: Optional[Dict[str, Any]] = None,
    ) -> LoginConsentData:
        """
        Generate a VerusID LoginConsentRequest for mobile wallet auth.

        Creates a challenge that the wallet signs with the user's VerusID
        private key, proving identity without passwords.

        The resulting QR data can be displayed to the user; scanning with
        Verus Mobile produces a signed response proving VerusID ownership.

        Parameters
        ----------
        agent_identity : str
            The agent/service VerusID requesting login. Falls back to
            ``self.agent_identity``.
        redirect_uri : str
            Callback URI after wallet signs the consent.
        requested_access : list[str]
            Optional list of access scopes (e.g., ``["identity.read"]``).
        expires_seconds : int
            How long the challenge is valid (default 5 minutes).
        custom_fields : dict
            Additional fields to include in the consent payload.
        """
        agent = agent_identity or self.agent_identity
        challenge_id = secrets.token_hex(16)
        now = int(time.time())

        payload: Dict[str, Any] = {
            "system_id": self.network.value,
            "signing_id": agent,
            "challenge": {
                "challenge_id": challenge_id,
                "created_at": now,
                "expires": now + expires_seconds,
                "requested_access": requested_access or [],
            },
        }

        if redirect_uri:
            payload["redirect_uris"] = [redirect_uri]

        if custom_fields:
            payload["custom"] = custom_fields

        # VDXF-wrapped payload
        vdxf_payload = {
            VDXF_LOGIN_CONSENT: payload,
        }

        qr_data = json.dumps(vdxf_payload, separators=(",", ":"))

        result = LoginConsentData(
            challenge_id=challenge_id,
            agent_identity=agent,
            redirect_uri=redirect_uri,
            requested_access=requested_access or [],
            expires_at=now + expires_seconds,
            payload=vdxf_payload,
            qr_data=qr_data,
        )

        return result

    # ------------------------------------------------------------------
    # Marketplace Purchase Deep Links
    # ------------------------------------------------------------------

    def generate_purchase_link(
        self,
        product_identity: str,
        tier: str = "basic",
        price: Optional[float] = None,
        currency: str = "VRSCTEST",
        buyer_memo: str = "",
    ) -> MobileLinkResult:
        """
        Generate a deep link for purchasing a marketplace product.

        Encodes product identity, tier, and price into a VerusPay URI
        with structured memo data, allowing one-tap purchase from a
        Verus Mobile wallet.

        Parameters
        ----------
        product_identity : str
            The product's VerusID (e.g., ``DemoCodeHelper@``).
        tier : str
            License tier (basic / professional / enterprise).
        price : float, optional
            Price in the specified currency.
        currency : str
            Payment currency (default "VRSCTEST").
        buyer_memo : str
            Additional memo from the buyer.
        """
        if not product_identity:
            return MobileLinkResult(
                operation="purchase_link",
                success=False,
                error="product_identity is required",
            )

        # Structured memo embedding product + tier info
        memo_payload = json.dumps({
            f"{APP_NAMESPACE}_purchase": True,
            "product": product_identity,
            "tier": tier,
            "ts": int(time.time()),
            "buyer_memo": buyer_memo,
        }, separators=(",", ":"))

        payment = self.generate_payment_uri(
            destination=product_identity,
            amount=price,
            currency=currency,
            label=f"Agent: {product_identity}",
            message=f"License purchase — tier: {tier}",
            memo=memo_payload,
        )

        return MobileLinkResult(
            operation="purchase_link",
            success=True,
            uri=payment.uri,
            qr_data=payment.qr_data,
            data={
                "product_identity": product_identity,
                "tier": tier,
                "price": price,
                "currency": currency,
                "memo_payload": memo_payload,
            },
        )

    # ------------------------------------------------------------------
    # License Activation Deep Links
    # ------------------------------------------------------------------

    def generate_license_activation_link(
        self,
        license_identity: str,
        activation_code: str = "",
    ) -> MobileLinkResult:
        """
        Generate a deep link for activating a purchased license.

        After a buyer purchases a license SubID, this link lets the
        mobile wallet claim/activate it.

        Parameters
        ----------
        license_identity : str
            The license SubID (e.g., ``buyer123.DemoCodeHelper@``).
        activation_code : str
            Optional one-time activation code. Auto-generated if empty.
        """
        if not license_identity:
            return MobileLinkResult(
                operation="license_activation",
                success=False,
                error="license_identity is required",
            )

        code = activation_code or secrets.token_hex(8)
        payload = {
            f"{APP_NAMESPACE}_activate": True,
            "license": license_identity,
            "code": code,
            "ts": int(time.time()),
        }

        qr_data = json.dumps(payload, separators=(",", ":"))
        uri = f"{VRSC_URI_SCHEME}:activate?license={quote(license_identity)}&code={code}"

        return MobileLinkResult(
            operation="license_activation",
            success=True,
            uri=uri,
            qr_data=qr_data,
            data={
                "license_identity": license_identity,
                "activation_code": code,
            },
        )

    # ------------------------------------------------------------------
    # Model Access Token Generation
    # ------------------------------------------------------------------

    def generate_model_access_qr(
        self,
        model_identity: str,
        buyer_identity: str,
        access_token: str = "",
        endpoint: str = "",
    ) -> MobileLinkResult:
        """
        Generate a QR payload for model download/access.

        After purchasing and decrypting a model, the buyer's mobile
        wallet can scan this QR to configure their inference endpoint.

        Parameters
        ----------
        model_identity : str
            The model's VerusID.
        buyer_identity : str
            The buyer's VerusID (must match a valid license).
        access_token : str
            Bearer token for API access. Auto-generated if empty.
        endpoint : str
            Inference or download endpoint URL.
        """
        token = access_token or secrets.token_urlsafe(32)

        payload = {
            f"{APP_NAMESPACE}_model_access": True,
            "model": model_identity,
            "buyer": buyer_identity,
            "token": token,
            "endpoint": endpoint,
            "ts": int(time.time()),
        }

        qr_data = json.dumps(payload, separators=(",", ":"))

        return MobileLinkResult(
            operation="model_access",
            success=True,
            uri=endpoint or "",
            qr_data=qr_data,
            data={
                "model_identity": model_identity,
                "buyer_identity": buyer_identity,
                "access_token": token,
                "endpoint": endpoint,
            },
        )

    # ------------------------------------------------------------------
    # Utility — Batch QR Payload
    # ------------------------------------------------------------------

    def generate_generic_request_link(
        self,
        compact_payload: str,
        detail_types: Optional[List[str]] = None,
        requires_experimental: bool = False,
        legacy_fallback_uri: str = "",
        response_endpoint: str = "",
        allow_insecure_http: bool = False,
    ) -> MobileLinkResult:
        """
        Generate a compact GenericRequest deeplink.

        Format:
            verus://1/<compact payload>
        """
        payload = compact_payload
        error = _payload_error(payload)
        if not error and detail_types is not None:
            error = " ".join(_detail_errors(detail_types))
            if not error and _APP_AUTH in detail_types:
                error = "App Authorization is available for offline plan review only."
        if error:
            return MobileLinkResult(
                operation="generic_request_link",
                success=False,
                error=error,
            )

        if response_endpoint != "":
            endpoint_error = self.validate_response_endpoint(
                response_endpoint, allow_insecure_http=allow_insecure_http
            )
            if endpoint_error:
                return MobileLinkResult(
                    operation="generic_request_link",
                    success=False,
                    error=endpoint_error,
                )

        uri = f"{GENERIC_REQUEST_URI_PREFIX}{payload}"
        data = {
            "format": "GenericRequest",
            "uri_prefix": GENERIC_REQUEST_URI_PREFIX,
            "detail_types": detail_types or [],
            "requires_experimental_deeplinks": bool(requires_experimental or _EXPERIMENTAL.intersection(detail_types or [])),
            "payload_verified": False,
            "legacy_formats_still_supported": True,
            "wallet_release": VERUS_MOBILE_WALLET_CAPABILITIES["release"]["current"],
            "wallet_review_required": True,
        }
        if legacy_fallback_uri:
            data["legacy_fallback_uri"] = legacy_fallback_uri
        if response_endpoint:
            data["response_endpoint"] = response_endpoint
            data["insecure_http_explicitly_enabled"] = allow_insecure_http is True

        return MobileLinkResult(
            operation="generic_request_link",
            success=True,
            uri=uri,
            qr_data=uri,
            data=data,
        )

    def generate_identity_update_request_link(
        self,
        compact_payload: str,
        legacy_fallback_uri: str = "",
    ) -> MobileLinkResult:
        """Generate a GenericRequest deeplink for IdentityUpdateRequest."""
        result = self.generate_generic_request_link(
            compact_payload=compact_payload,
            detail_types=["IdentityUpdateRequest"],
            requires_experimental=True,
            legacy_fallback_uri=legacy_fallback_uri,
        )
        if result.success:
            result.operation = "identity_update_request_link"
            result.data["requires_z_seed_for_credential_encryption"] = True
            result.data["credential_key"] = "vrsc::identity.credential"
        return result

    def generate_user_data_request_link(
        self,
        compact_payload: str,
        response_endpoint: str = "",
        allow_insecure_http: bool = False,
    ) -> MobileLinkResult:
        """Wrap an already encoded UserDataRequest payload.

        Mobile v1.1.1 reviews full credential requests. Never silently expand
        a partial request. This helper does not inspect or approve credentials.
        """

        result = self.generate_generic_request_link(
            compact_payload=compact_payload,
            detail_types=["UserDataRequest"],
            requires_experimental=True,
            response_endpoint=response_endpoint,
            allow_insecure_http=allow_insecure_http,
        )
        if result.success:
            result.operation = "user_data_request_link"
            result.data["credential_mode"] = "CREDENTIAL/FULL_DATA"
            result.data["signed_encrypted_response_required"] = True
        return result

    def generate_data_packet_request_link(
        self,
        compact_payload: str,
        response_endpoint: str = "",
        allow_insecure_http: bool = False,
    ) -> MobileLinkResult:
        """Wrap an already encoded DataPacketRequest payload."""

        result = self.generate_generic_request_link(
            compact_payload=compact_payload,
            detail_types=["DataPacketRequest"],
            requires_experimental=True,
            response_endpoint=response_endpoint,
            allow_insecure_http=allow_insecure_http,
        )
        if result.success:
            result.operation = "data_packet_request_link"
            result.data["wallet_review_and_signature_required"] = True
            result.data["multi_detail_response"] = True
        return result

    def validate_response_endpoint(
        self, endpoint: str, *, allow_insecure_http: bool = False
    ) -> str:
        """Return an error string when a response endpoint violates policy."""

        if not isinstance(endpoint, str):
            return "Invalid response_endpoint"
        try:
            parsed = urlparse(endpoint)
            if (not parsed.hostname or parsed.username is not None or parsed.fragment
                    or parsed.port == 0 or "\\" in endpoint or any(c.isspace() or ord(c) < 32 for c in endpoint)):
                return "Invalid response_endpoint"
        except (ValueError, TypeError):
            return "Invalid response_endpoint"
        if parsed.scheme == "https":
            return ""
        if (
            allow_insecure_http is True
            and self.insecure_http_environment_enabled
            and parsed.scheme == "http"
            and parsed.netloc
        ):
            return ""
        return (
            "response_endpoint must use HTTPS; HTTP requires both the "
            "allow_insecure_http request option and the environment-level "
            "VERUS_MOBILE_ALLOW_INSECURE_HTTP gate in development/local/test"
        )

    def generate_app_encryption_request_link(
        self,
        compact_payload: str,
        requests_secret_key_material: bool = False,
        legacy_fallback_uri: str = "",
    ) -> MobileLinkResult:
        """Generate a GenericRequest deeplink for AppEncryptionRequest."""
        result = self.generate_generic_request_link(
            compact_payload=compact_payload,
            detail_types=["AuthenticationRequest", "AppEncryptionRequest"],
            requires_experimental=True,
            legacy_fallback_uri=legacy_fallback_uri,
        )
        if result.success:
            result.operation = "app_encryption_request_link"
            result.data["requires_z_seed"] = True
            result.data["requests_secret_key_material"] = bool(requests_secret_key_material)
            result.data["can_encrypt_response_descriptor"] = True
            result.data["wallet_release_support_unverified"] = True
        return result

    def get_mobile_capabilities(self) -> Dict[str, Any]:
        """
        Return a capability snapshot for Verus Mobile integration guidance.

        This is intended for agent responses when deciding whether mobile can
        execute a workflow that might otherwise be desktop-only.
        """
        snapshot = json.loads(json.dumps(VERUS_MOBILE_WALLET_CAPABILITIES))
        snapshot["runtime"] = {
            "network": self.network.value,
            "helper_enabled": self.enabled,
        }
        return snapshot

    def encode_qr_base64(self, data: str) -> str:
        """Base64-encode a QR payload (for compact transmission)."""
        return base64.urlsafe_b64encode(data.encode()).decode()

    def decode_qr_base64(self, encoded: str) -> str:
        """Decode a base64-encoded QR payload."""
        return base64.urlsafe_b64decode(encoded.encode()).decode()
