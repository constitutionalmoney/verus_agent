# Structuring Verus DREAM applications

Architecture rechecked 2026-12-22.
Source facts come from the official
[DREAM model](https://verus.io/dream), [developer start page](https://verus.io/build/start),
and the pinned libraries in [SDK and primitives](SDK_AND_PRIMITIVES.md).

DREAM means Decentralized, Rights-preserving, Encrypted Application Model.
The app prepares a request, the user reviews it in their wallet, and the app
validates the signed response. Applications retain their own interfaces,
services and business logic; users may select different identities for
different contexts. Encrypted storage may be local, server hosted or associated
with an identity. Encrypted on-chain content still leaves observable updates.
The official examples are in development. VerusSky adds verified profile
links and donations or subscriptions to an existing social service. Verus
Notes uses a wallet-unlocked local vault and optional encrypted cloud sync.
Both fit DREAM. Choose a canonical store and recovery model per data type.

## A serverless DREAM design

**Proposed architecture.** A static client can own the UI, business rules,
verification and encryption without an always-on application signer or
central user database. Wallet approval lets each installation use its own
delegate. A shared storage identity can accept encrypted app records without
a wallet prompt for each authorized storage write. See the
[December wallet contract](MOBILE_V1.1.1-1.md) and the [Zdar case study](ZDAR.md).

| Boundary | Source of truth | What to keep out |
|---|---|---|
| App publisher | Central app VerusID and versioned namespace, pinned in the client | Never distribute the central signing key with static assets. |
| Local installation | Separate delegate and device keys, encrypted session state, pending operations | No shared browser credentials, wallet seeds or recovery exports. Review code delivery and origin trust. |
| User and wallet | User-selected ID, encrypted grant credential, revocation and recovery | Never infer user consent from possession of a delegate key or an old response. |
| Optional shared storage | Current storage ID authorities for write access, encrypted application records for sync | Keep plaintext, credentials and raw private indices off public storage. Encryption cannot hide every timing or identity relationship. |
| Optional transport | A bounded reply mailbox, redirect or private manual return | Keep decryption keys on the client. Treat redirects, logs and relay metadata as potential disclosures. |
| Network | Validated identity revisions, transaction inclusion and confirmation depth | Browser apps must never receive node or wallet RPC credentials. A gateway can observe traffic or give stale results. |

Start with a local encrypted vault when the app needs no shared writes.
For shared state, give each record a version, namespace, stable ID and
authenticated context including network and intended audience. Encrypt
before persistence with a reviewed implementation. The agent's
`storage.py` method `store_data(encrypt=True)` only sets metadata around
Base64 data. It cannot supply this protection.

1. Connect using a fresh signed app authorization request. Bundle a channel
   only when needed. Keep the encrypted reply recipient independent of the
   long-lived storage authority. Issue identities through a separate,
   explicitly trusted source only if the user needs them.
2. Verify the matching successful grant and actual storage authorities.
   Scope a session to the user, app, system, delegate, storage set and
   current revisions. Check them again before privileged operations. Fail
   closed on stale reads, changed authority, revoked access or a profile switch.
3. In a separately authorized application, serialize writes per storage
   identity. Persist an outbox entry, read the current outpoint and preserve
   unrelated current `contentmultimap` entries on replacement. Reconcile
   concurrent writers by rereading and merging intended changes. Check
   transaction status before retrying. Verify confirmed current state and
   use historical content only for the intended record history.
4. Plan for device loss, recovery, grant removal, storage reclamation and
   rotation of future channel or group keys. Test restoring from encrypted
   backups. Identity recovery alone cannot reconstruct lost local data.

This design still needs a way to distribute code and reach the network.
List any hosted issuer, relay, gateway or sync service and its visibility.
Do not trust client-side rules to protect another party's resources.
Enforce shared invariants through verifiable records and authoritative
controls. A backend can still be appropriate for a service's own records.
The agent's human approval and per-mutation gates apply independently.

## Proposed application boundaries

This structure is an integration proposal, not an upstream-required framework:

```text
dream/
  requests/       typed details, request order, pinned binary serialization
  transport/      QR/deeplink presentation and HTTPS binary callbacks
  verification/   expected network/signer, signed envelope, decrypted details
  sessions/       request hash/ID, expiry, consumed state and replay rejection
  vault/          client-side encryption and intentional ciphertext-only sync
  grants/         scoped delegation, current control, revocation and recovery
  sync/           encrypted record versions, conflict resolution and retries
  receipts/       consent result, broadcast state, verified chain outcomes
```

Before implementation, use the repository's cross-project activation contract:
declare canonical store, actor model, privacy boundary, non-goals, Testnet and
the smallest capability/RPC set. Keep business data canonical where the project
declares it; an identity entry does not automatically replace every database.
Separate permission to authenticate, disclose data, sign a statement, pay,
update an identity, and delegate authority.

## Request lifecycle

Start with the [QR decision guide](QR_REQUESTS.md). Check the declared plan
offline with `verus.mobile.review_request`. The Valu lab's partial credential
flow and BuildWithDreams transaction template do not establish Mobile v1.1.1-1
support. If a narrower disclosure cannot work, stop and explain the limitation.
For currency projects, review [definition options](CURRENCY_OPTIONS.md) and
[the mandatory daemon upgrade](PROTOCOL_V1.3.md) independently of login.

1. Define one bounded action, requesting app identity, expected Testnet system,
   minimum scopes, response identity policy and expiry.
2. Build typed ordinal details with pinned primitives. Prefer minimal details;
   respect backup/auth/action ordering and Mobile's URL-size/subset limits.
3. Prepare a response-encryption address where required. User-data credentials
   require one in the verified Mobile source. Do not expose spending material
   to the web page or callback service.
4. Authorize any application signing separately, then sign. Persist exact
   request bytes, request hash, IDs, expiry and outstanding/consumed state in
   the app's session store. Do not log full sensitive requests.
5. Present `toWalletDeeplinkUri()` as a mobile link or QR. The wallet performs
   visible human review. Show compatible wallet/build and experimental-setting
   requirements in the app before the handoff.
6. For POST, receive a bounded `application/octet-stream` body. Use
   fresh parser objects; do not parse signed binary as arbitrary JSON. Verify
   envelope signature/network/signer, decrypt through the intended key boundary,
   validate each detail, match exact request ID/hash and expected scopes, enforce
   expiry, and atomically consume the session to prevent replay.
7. Store only the minimum permitted receipt. Follow up independently for
   operation status, transaction confirmation and current-state readback when
   the request involved a mutation. A signed response proves neither payment
   settlement nor confirmed ownership by itself.

The pinned ID client `verifyGenericResponse` verifies the signed envelope but
does not implement this app's outstanding-session/consumption policy. In
Mobile, ordinary login uses `request.getRawDataSha256()`. App Authorization
uses `request.getRawDataSha256(true)` and requires the full
[authorization verifier](MOBILE_V1.1.1-1.md). See the
[v1.1.1 guide](MOBILE_V1.1.1.md) for the November review and upload
behavior and the [October response guide](MOBILE_V1.1.0-21.md) for the earlier
binary delivery, signing and encryption reference.

## Feature design choices

| Use case | Suggested starting point | Additional contract |
|---|---|---|
| Sign in | Authentication detail and HTTPS callback | Identity/network policy, short-lived session, replay prevention |
| Connected app | Authentication then App Authorization, optional final App Encryption | Review the delegate, storage set, recovery controls and encrypted reply. Keep storage discovery separate. |
| Encrypted app vault | Authentication followed by signed App Encryption | Verify scope and current/signing-height authority. Require device-local derivation and an encrypted response. Local agent task activation stays blocked. |
| Credential collection | Scoped User Data request | CREDENTIAL/FULL_DATA subset, selective disclosure, encryption, credential validity and requested signer |
| Statement approval | Data Packet request | Review each statement/object, exact byte hash, signer and each returned signature |
| User-owned content update | Identity Update detail | Current UTXO, intended map preservation, namespace/authority checks, serial writes, confirmation/readback |
| Register or transfer a VerusID | Native wallet ceremony in v1.1.1 | Registration needs separate commitment/confirmation/reveal; transfer needs control and funds review. Neither is a new general-purpose app deeplink or agent capability. |
| Invoice | VerusPay V4 detail | Currency/network/expiry/destination checks, separate payment receipt and confirmation |
| Onboarding gift | Wallet-created gift card/backup flow | Bearer secret custody, funded/claimed state, wallet approval, NFC capacity and backup verification |

Use [Verus Notes](https://github.com/Meyse/verus-notes-testnet) as a Testnet
alpha reference for a locally verified encrypted vault, not a ready-to-deploy
template. Community projects use different/older SDK pins; reconcile them
before combining code. [Community records](COMMUNITY_PROJECTS.md) document
their actual source snapshots and limitations.

## Proposed acceptance checks for a future implementation

Use synthetic fixtures to cover expired/wrong-network/wrong-signer requests,
unsigned/scaffold-only signatures, callback substitutions, mismatched request
hash or detail IDs, partial multi-detail responses, ciphertext tampering,
duplicate callbacks, parser reuse and declined wallet actions. Verify local
and encrypted-cloud recovery without copying keys into a server or logs.
Then obtain separate authority for any device, external Testnet or mutation
test. With an approved Android emulator, compare experimental settings off
and on. Check the visible app and delegate names, cancellation before fees,
app restart after submission, return delivery, fee-free repeat sign-in and
storage reclamation. Use disposable Testnet profiles and keep local daemon
RPC private. See [local node checks](PROTOCOL_V1.3.md). The agent supplies
offline reference material and plan review only.
