# Verus Mobile integration

Start with [Mobile v1.1.1-1](knowledge/MOBILE_V1.1.1-1.md) for experimental
connected apps on the Android GitHub APK and announced iOS TestFlight release.
Use `verus.mobile.capabilities` for discovery. Review the exact signed request,
encrypted response, storage controls and revocation path in a consuming app.
The agent reviews declarations only for this handshake. See
[Zdar](knowledge/ZDAR.md) for a browser example.

The [v1.1.1 implementation guide](knowledge/MOBILE_V1.1.1.md) covers
native registration, modification, transfer and linking, local upload
encryption, App Encryption authentication and read batching. The [October
store guide](knowledge/MOBILE_V1.1.0-21.md) preserves the `v1.1.0-21` evidence
and protocol examples. See also [SDK migration](knowledge/SDK_AND_PRIMITIVES.md)
and [DREAM structure](knowledge/DREAM_APPS.md). Treat each distribution
channel and installed build separately.

Use the [December QR guide](knowledge/QR_REQUESTS.md) before adapting
either community creator or the Valu lab. The read-only
`verus.mobile.review_request` task checks a declared plan with no payload.
An empty error list does not verify the encoded request. The November wallet
accepts valid invoice tags, including on burns, and rejects Sapling invoice
destinations. It requires full credential requests and rejects packet
transmittal and custom transaction templates.

`VerusMobileHelper` is a Testnet-only, offline helper for URI and deep-link
metadata. It does not encode the compact `GenericRequest` protocol payload,
sign requests, hold wallet keys, submit blockchain transactions, or approve a
request for the user.

## Safe activation

Use the `wallet_review` activation stage before exposing mobile request links
in another project. For that project, first declare its canonical data source,
actor model, privacy boundary, non-goals, and smallest capability set. Then:

1. use synthetic data and VRSCTEST;
2. wrap the canonical unpadded Base64URL of the signed binary request once,
   keeping the complete URI shorter than 2046 characters;
3. inspect it on the exact target device and wallet build;
4. verify requested scopes, signer, destination, amount, callback, and expiry;
5. let the wallet present the final user review;
6. validate the signed/encrypted response server-side;
7. keep the feature behind its project flag until the complete flow passes.

A QR code, deep link, successful decode, allowlist entry, or generated request
is not authorization.

## Supported helper surfaces

```python
from verus_agent.mobile import VerusMobileHelper

helper = VerusMobileHelper(agent_identity="SyntheticAgent@")

capabilities = helper.get_mobile_capabilities()

# Transport examples with synthetic bytes only. Use the pinned SDK's
# toQrString() result for a real reviewed request.
user_data = helper.generate_user_data_request_link(
    compact_payload="c3ludGhldGlj",
    response_endpoint="https://example.invalid/callback",
)

data_packet = helper.generate_data_packet_request_link(
    compact_payload="c3ludGhldGlj",
    response_endpoint="https://example.invalid/callback",
)
```

User Data, Data Packet, Identity Update, App Authorization, App Encryption
and delegated requests require experimental deeplinks. Agent task activation
for App Authorization and App Encryption links remains blocked.
HTTPS is required by default. The helper
allows HTTP only when the caller explicitly selects `allow_insecure_http=True`
and the process sets `VERUS_MOBILE_ALLOW_INSECURE_HTTP=true` while
`VERUS_RUNTIME_ENVIRONMENT` is `development`, `local`, or `test`. Production
always rejects HTTP.

## VerusPay V4 and Gift Cards

The release publishes VerusPay V4 invoices inside `GenericRequest`, smaller QR
codes, burn invoices, and expanded Gift Card flows. Version 0.5.0 records these
capabilities but does not construct or fund Gift Cards. Funding, burning,
identity update, signing, and broadcast are mutations and require the separate
Testnet mutation contract in `docs/CROSS_PROJECT_ACTIVATION.md`.

## Response handling

Treat every wallet response as untrusted input until protocol validation,
signature verification, request correlation, scope enforcement, expiry checks,
and replay prevention succeed. Encrypted GenericResponses reduce disclosure in
transport but do not remove the need for authorization, privacy minimization,
or secure server-side handling.

Never store or print credentials, WIFs, keys, seed phrases, identity
inventories, real participant data, private endpoints, or response plaintext in
logs, prompts, tests, fixtures, Git, or CI artifacts.
