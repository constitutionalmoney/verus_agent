# Build and review QR requests for Verus Mobile

Updated 2026-12-22. For **App Authorization** on Mobile v1.1.1-1 follow
[the connected app contract](MOBILE_V1.1.1-1.md). Use only authentication,
authorization and optional final App Encryption. This path has distinct
correlation and expiry rules. Discover storage in a subsequent signed login.
For the December 15 community examples below, keep the original
[November wallet](MOBILE_V1.1.1.md) and [SDK pins](SDK_AND_PRIMITIVES.md)
in view. A decode or signature alone cannot authorize a payment or ID edit.

| Surface | Useful implementation evidence | Limits |
|---|---|---|
| [Meyse](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/README.md) | Request forms, [Express routes](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/src/server.ts), shared request utilities and a [Valu Wallet credential lab](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/credential-lab/README.md) | Its partial-disclosure and issuer-to-wallet experiments target other wallet code. |
| [BuildWithDreams](https://github.com/BuildWithDreams/verus-identity-update-qr-creator-main/blob/ea8621e2e17db7851fa3e9b74ca2fb046feae2d6/README.md) | The same basic request kinds, plus [service-signed identity updates](https://github.com/BuildWithDreams/verus-identity-update-qr-creator-main/blob/ea8621e2e17db7851fa3e9b74ca2fb046feae2d6/src/routes/requests/serviceSigner.ts) and [transaction templates](https://github.com/BuildWithDreams/verus-identity-update-qr-creator-main/blob/ea8621e2e17db7851fa3e9b74ca2fb046feae2d6/src/routes/requests/txSigning.ts) | A custom transaction template has no validator in the pinned Mobile build. Never route it through a data signature or invoice. |
| [Valu showcase](https://showcase.valu.earth/) | The page labelled Testnet exposes Requests and Credential lab. Pick a signer, kind, details, then inspect the QR and link. The lab separates receiving an offer from sharing a credential. | Public HTML and eight static resources reviewed. Five matched the Meyse assets after newline normalization. The main app, lab and step scripts differed. Backend revision, network, signing and wallet behavior remain unverified. Never enter private data, sign, or upload test material to this site. |

## Review the plan offline

```python
from verus_agent.mobile import review_request

plan = review_request(
    ["AuthenticationRequest", "IdentityUpdateRequest"],
    testnet=True, signed=True, height=100, expiry_height=105,
)
assert not plan["errors"]
assert plan["requires_experimental_deeplinks"]
```

The read-only task `verus.mobile.review_request` uses the same arguments
with `detail_types` as the list key. For User Data set `credential_mode` to
`CREDENTIAL/FULL_DATA` and `encrypted_response=True`. For Data Packet use
`packet_mode="FOR_USERS_SIGNATURE"`. For App Encryption the recipient is a
**detail** field (`app_encryption_recipient` in the review) and task activation
remains blocked. Set `app_or_delegator=True` when declaring that scope.
For a scoped login, provide `now` and `expiry_time` in Unix seconds to the
reviewer. On the generic link task, declare the same scope and specify
`return_storage_identities=True` only for a separate storage login.
See the [connected app checks](MOBILE_V1.1.1-1.md).
Review errors and the returned scope even if task dispatch succeeds.
These declarations cannot authenticate the bytes inside an opaque link.

## Assemble an interoperable request

1. Define one action and expected responder. Keep issuer, requesting signer,
   responding identity, update subject, parent and response-encryption
   recipient distinct. Use test-only data, pinned dependencies and one copy
   of each primitives class. Check the actual daemon system ID and wallet
   profile. Port inference and a Testnet UI badge are insufficient.
2. Establish an expiring app session with a unique unpredictable correlation
   ID. Generate compact IDs using the chosen SDK. Bind envelope `requestID`,
   individual detail IDs and the local session explicitly. In the
   [shared update route](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/src/routes/requests/updateIdentity.ts) the
   form's `requestId` is put in the detail. It need not populate the envelope.
3. Construct typed details in order. The [pinned ID client](https://github.com/VerusCoin/verusid-ts-client/blob/e18701f69153c9eb81927a5c9dfff794bc974a26/src/VerusIdInterface.ts#L2733-L2802)
   puts a single optional backup first and authentication first or directly
   after it. Provisioning and App Encryption each occur at most once and
   require prior authentication. At most one invoice or identity update
   closes the list. The [Mobile dispatcher](https://github.com/VerusCoin/Verus-Mobile/blob/d82d0e8ea457979778a857c9812b7aa29ebd0410/src/utils/deeplink/validator/envelopeValidator.js)
   checks each recognized detail. Only an envelope composed entirely of
   invoice, spendable key or wallet backup details can omit a signature,
   and explicit app/delegator scope always requires signing. Avoid secrets
   and key-bearing requests in agent workflows.
4. Use `GenericRequest.FLAG_IS_TESTNET`, `createdAt` in seconds, explicit
   `responseURIs`, any required encryption target and a matching signer
   system. Compare [Meyse](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/src/routes/utils.ts#L166-L269) and
   [BuildWithDreams](https://github.com/BuildWithDreams/verus-identity-update-qr-creator-main/blob/ea8621e2e17db7851fa3e9b74ca2fb046feae2d6/src/routes/utils.ts#L130-L225).
   Both forms translate input `"1"` to redirect and `"2"` to POST. The
   [actual SDK constants](https://github.com/VerusCoin/verus-typescript-primitives/blob/d5e3068021cfa83e3aae489403f4d63aad0c1a6c/src/vdxf/classes/ResponseURI.ts) are **TYPE_POST = 1** and
   **TYPE_REDIRECT = 2**. Construct with
   `ResponseURI.fromUriString(approvedUrl, ResponseURI.TYPE_POST)`.
   Require an allowlisted HTTPS origin and exact path, no credentials,
   fragments or caller-controlled host. Prefer POST for sensitive responses.
5. After a separate human signing decision, use a reviewed signer and
   `verifyGenericRequest` on the final object. The sample RPC path signs
   `getRawDataSha256(false)` and attaches decoded signature bytes.
   Keep the exact unsigned hash and signed bytes in protected session state.
   A change to a URI, network, subject, expiry or detail requires fresh review
   and signing. Never copy sample key handling, display payload logs or
   infer authority from a configured identity.
6. Render [toWalletDeeplinkUri()](https://github.com/VerusCoin/verus-typescript-primitives/blob/d5e3068021cfa83e3aae489403f4d63aad0c1a6c/src/vdxf/classes/request/GenericRequest.ts#L201-L223)
   for a clickable link or a QR that contains the link. `toQrString()` is the
   compact payload only. [Base64URL](https://github.com/VerusCoin/verus-typescript-primitives/blob/d5e3068021cfa83e3aae489403f4d63aad0c1a6c/src/vdxf/classes/envelope/GenericEnvelope.ts) covers
   the serialized binary. Never Base64-encode JSON or the URI again.
   [Mobile rejects](https://github.com/VerusCoin/Verus-Mobile/blob/d82d0e8ea457979778a857c9812b7aa29ebd0410/src/sagas/deeplink.js#L43) a complete URI of 2046
   characters or more. The Python helper accepts a canonical unpadded payload
   and adds `verus://1/` once. It checks transport shape only. The generic
   task requires a declared list of details. The Python helper cannot compare
   those declarations or an endpoint hint against the signed payload.
7. Require a project flag, wallet review stage, and **Wallet Settings →
   General Settings → Enable experimental deeplinks** for Identity Update,
   User Data, Data Packet and App Encryption on the pinned wallet. Never
   simulate consent. A cancelled request ends without an automatic retry.

## Choose the correct detail

### Identity update or authentication

Build the narrowest allowed change. Resolve the current subject, exact parent,
system and outpoint. Read current state again before submission. Review
controller, threshold, recovery, revocation, private address and publication
changes separately. Never let an arbitrary form override the target identity.

```ts
// Typed fragment for the Mobile v1.1.1 primitives pin. Values come from
// the resolved VRSCTEST subject and this session, with no signing here.
const update = IdentityUpdateRequestDetails.fromCLIJson(
  { name: subject.name, parent: subject.parent, contentmultimap: approvedChanges },
  { requestid: detailId.toJson(), systemid: systemId, expiryheight: String(expiryHeight) }
)
const terminal = new IdentityUpdateRequestOrdinalVDXFObject({ data: update })
```

[The parser](https://github.com/VerusCoin/verus-typescript-primitives/blob/d5e3068021cfa83e3aae489403f4d63aad0c1a6c/src/vdxf/classes/identity/IdentityUpdateRequestDetails.ts#L349-L390)
splits entries with `data` into `PartialSignData` in `signDataMap`, resolving
FQN keys separately from address keys. Other entries form `PartialIdentity`.
Reject collisions after key normalization. Protect private uploads locally.
The [wallet](https://github.com/VerusCoin/Verus-Mobile/blob/d82d0e8ea457979778a857c9812b7aa29ebd0410/src/utils/deeplink/validator/identityUpdateRequestValidator.js)
checks the intended chain and, when supplied, expiry at least four blocks
ahead and below 500,000,000. Keep authentication expiry in seconds separate
from this height. Use [recipient constraints](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/src/routes/requests/authentication.ts)
on the auth detail. A successful login does not authorize an update.
For the separate daemon `updateidentity` path, preserve intended current
multimap entries and serialize writes. A removal or replacement cannot erase
historical data. Verify the resulting current record after confirmation.

The BuildWithDreams service example looks up name and parent, attaches
content changes, inserts a callback, signs as a service and polls status.
Treat the decoded txid as untrusted. An application must verify the response,
current outpoint, intended changes and resulting identity. Use a configured
callback origin and a durable, single-use session instead of trusting
redirect parameters or in-memory status.

### User Data, Data Packet and credential offers

- [Mobile User Data](https://github.com/VerusCoin/Verus-Mobile/blob/d82d0e8ea457979778a857c9812b7aa29ebd0410/src/utils/deeplink/validator/userDataRequestValidator.js)
  requires a signed `CREDENTIAL` + `FULL_DATA` request, a valid envelope
  `encryptResponseToAddress` and nonempty, single-key search objects with
  Buffer values. Check signer restrictions and actual matching on device.
  [Meyse](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/src/routes/requests/userData.ts) converts text to UTF-8
  buffers and permits an omitted address. [BuildWithDreams](https://github.com/BuildWithDreams/verus-identity-update-qr-creator-main/blob/ea8621e2e17db7851fa3e9b74ca2fb046feae2d6/src/routes/requests/userData.ts)
  constructs string values and lacks this envelope target in that route.
  Neither form alone proves correct binary hashes or credential matching.
  Do not expand a selected-fields request to the full credential.
- [Mobile Data Packet](https://github.com/VerusCoin/Verus-Mobile/blob/d82d0e8ea457979778a857c9812b7aa29ebd0410/src/utils/deeplink/validator/dataPacketRequestValidator.js)
  requires a signed request for the user's signature, with one or more
  strings or `DataDescriptor` objects. It rejects transmittal to the user.
  A request signature, packet signature and issuer attestation are separate
  proofs. Check the exact objects, statements, flags and recipient before
  asking for consent. Neither an attestation nor a packet signature spends
  funds.
- **Valu lab only.** The [issuer path](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/credential-lab/src/request.ts)
  places recipient-constrained authentication before a transmittal packet.
  It uses a hashed `URLRef` inside `CrossChainDataRef`, `VdxfUniValue` and
  `DataDescriptor`. Hash the decoded packet bytes, never the printable hex.
  Use controlled HTTPS storage, size limits, expiry, digest verification and
  a strict parser before display. Reject arbitrary fetch targets. Never use
  public paste services for private material.
- The [lab's nested descriptor](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/credential-lab/src/attestation.ts)
  puts key, MIME type and value inside the issuer-signed leaf bytes. A flat
  outer label alone does not bind the meaning of a shared field. Require
  exactly one MMR descriptor and signature pair. Recompute the root from
  the entire ordered hash list, match each disclosed SHA-256 of object
  bytes followed by salt in order, and verify the issuer at signing height.
  The lab checks salts of at least 16 bytes and uniqueness before redaction.
- The [partial-sharing tests](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/credential-lab/tests/partial.test.ts)
  require one credential, exact requested keys, matching issuer and request
  ID, no extra hidden content, and a matching title when shared. An omitted
  recipient or expiry remains unverified. If the application needs either,
  require disclosure or stop. This is an experimental lab contract, separate
  from the December daemon version and the released Mobile subset.

### Invoice, App Encryption and custom transaction template

- Both [invoice builders](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/src/routes/requests/invoice.ts) expose
  [flag controls](https://github.com/BuildWithDreams/verus-identity-update-qr-creator-main/blob/ea8621e2e17db7851fa3e9b74ca2fb046feae2d6/src/routes/requests/invoice.ts). Use exact integer
  units, verify amount, currency, system, destination, conversion policy,
  slippage and expiry independently. If tagged, supply a real
  `CompactXAddressObject` to [VerusPayInvoiceDetails](https://github.com/VerusCoin/verus-typescript-primitives/blob/d5e3068021cfa83e3aae489403f4d63aad0c1a6c/src/vdxf/classes/payment/VerusPayInvoiceDetails.ts).
  A checkbox or `tagAddress` field alone does not populate `tag` in these
  routes. [v1.1.1 validator tests](https://github.com/VerusCoin/Verus-Mobile/blob/d82d0e8ea457979778a857c9812b7aa29ebd0410/src/utils/__tests__/unit/verusPayInvoiceDetailsValidator.unit.test.js)
  accept valid tagged invoices including a tagged burn. [Sapling invoice
  destinations](https://github.com/VerusCoin/Verus-Mobile/blob/d82d0e8ea457979778a857c9812b7aa29ebd0410/src/utils/deeplink/validator/verusPayInvoiceDetailsValidator.js)
  remain unsupported. Distinguish an intentional burn from payment to a
  destination. Never promise a price effect or substitute an invoice for
  exchange execution.
- [BuildWithDreams](https://github.com/BuildWithDreams/verus-identity-update-qr-creator-main/blob/ea8621e2e17db7851fa3e9b74ca2fb046feae2d6/src/routes/requests/encryption.ts) requires
  `encryptToZAddress`. [Meyse](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/src/routes/requests/encryption.ts)
  accepts omission. Follow [Mobile](https://github.com/VerusCoin/Verus-Mobile/blob/d82d0e8ea457979778a857c9812b7aa29ebd0410/src/utils/deeplink/validator/appEncryptionRequestValidator.js)
  and require a valid detail response target even for viewing-only requests.
  Authenticate first. Check current and historical signer authority and
  indices in 0 through 2147483647. See the [SDK migration](SDK_AND_PRIMITIVES.md)
  for `derivationID` versus `secondaryDerivationID`. Never request or return
  spending material through the agent.
- **Unsupported.** The BuildWithDreams signing route validates even hex,
  positive per-currency amounts and fee, converts decimal strings to base
  units, and serializes a custom `tx-signing-template` JSON body in a
  `GeneralTypeOrdinalVDXFObject`. Its optional service signature covers
  the request. [Route tests](https://github.com/BuildWithDreams/verus-identity-update-qr-creator-main/blob/ea8621e2e17db7851fa3e9b74ca2fb046feae2d6/__tests__/txSigning.test.js) and the
  [wallet patch proposal](https://github.com/BuildWithDreams/verus-identity-update-qr-creator-main/blob/ea8621e2e17db7851fa3e9b74ca2fb046feae2d6/docs/verus-mobile-tx-signing-patch-plan.md)
  cannot establish transaction review, signature or broadcast support.
  Require a recognized wallet protocol, independently decoded inputs,
  outputs, change, fees and user review in any future implementation.
  Keep execution disabled.

## Callback contract

For the community examples below use bounded HTTPS `application/octet-stream`
POST bytes. For App Authorization use the [December verifier](MOBILE_V1.1.1-1.md)
with `request.getRawDataSha256(true)` and separate timely admission from
later confirmation. For the ordinary request path reject unknown,
expired, duplicate and wrong-environment sessions. Parse with a fresh
`GenericResponse` and require complete consumption. Verify signer, system,
signature height, time and expected authority. Match the signed request ID,
SHA-256 type, `request.getRawDataSha256()` and each expected detail ID.
Decrypt only for the intended recipient after envelope checks. Reject
plaintext downgrades, extras, missing details and unrequested scopes.
Atomically mark the verified session consumed and store a minimal receipt.
Reconcile chain effects separately.

Compare the [lab verifier](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/credential-lab/src/response.ts) and
[response store](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/credential-lab/src/response-store.ts). A diagnostic
file can contain failed results and disclosed fields. Never copy that storage
model into a production application. Test tampering, replay, wrong keys,
unknown signers, device cancellation and a lost callback with synthetic
fixtures. Follow the [DREAM application boundaries](DREAM_APPS.md).
