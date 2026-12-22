# Verus Mobile v1.1.1-1

Reviewed 2026-12-22 for **VRSCTEST**. The December 18
[GitHub tester release](https://github.com/VerusCoin/Verus-Mobile/releases/tag/v1.1.1-1)
offers an Android APK. [Android source](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/android/app/build.gradle)
sets version 1.1.1 build 1. The supplied announcement also names iOS
[TestFlight](https://testflight.apple.com/join/A6e5WS35). The invitation
identifies the beta. It cannot establish the build available to an account.
No installation, store refresh, binary equivalence or device test was performed.
Keep the [November identity guide](MOBILE_V1.1.1.md) and
[October store record](MOBILE_V1.1.0-21.md) separate.

Enable **Wallet Settings → General Settings → Enable experimental deeplinks**
on the test wallet. Gate these flows in the app too. Keep a way to decline
and a recovery path when a user changes profile, device or build. See
[DREAM architecture](DREAM_APPS.md), [SDK versions](SDK_AND_PRIMITIVES.md)
and [Zdar](ZDAR.md) for the browser implementation.

## Choose the smallest wallet request

| Intent | Details in wire order | Effect to verify |
|---|---|---|
| First connection or renewed instance approval | `AuthenticationRequest`, `AppAuthorizationRequest` | The user grants this instance permission to represent the named app in future requests. |
| Connect with a viewing channel | Same pair, then `AppEncryptionRequest` | Also validate and open the separately protected channel response locally. |
| Set up shared storage | Set `requiresSharedStorage` on authorization, optionally include a nested gift and offers | Verify the selected storage set and current control. This flag is independent of the channel. |
| Discover existing storage | A later signed `AuthenticationRequest` alone with `returnStorageIdentities` | Return an encrypted list under an existing grant. An empty list can be valid. |
| Request a later action | A separately signed scoped request from the approved delegate | Recheck the grant and require that action's own wallet review. |

The central app VerusID anchors the namespace. The local instance signs as
a distinct delegate. The user chooses a VerusID and Mobile records a private
authorization credential under it. A separate storage ID can let both
parties write while the user retains revocation and recovery. The credential,
storage control and channel keys have different lifetimes. No app acquires
the user's wallet keys or arbitrary spending permission through this flow.

## Build a connection

Source contract from the [ID client](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/authorization/handshake.ts#L333-L565),
[request codec](https://github.com/VerusCoin/verus-typescript-primitives/blob/a89f59a21f4735a9014a7a3a6c64b5d509b0d096/src/vdxf/classes/appauthorization/AppAuthorizationRequestDetails.ts)
and [wallet validator](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/src/utils/deeplink/validator/appAuthorizationRequestValidator.js).
This TypeScript fragment uses typed values supplied by an integrating app.
The signer, request store and wallet UI are separate application components.

```ts
import { createAppAuthorizationRequest } from "verusid-ts-client";
import { ResponseURI } from "verus-typescript-primitives";
import BN from "bn.js";

const createdAt = new BN(Math.floor(Date.now() / 1000));
const template = createAppAuthorizationRequest({
  isTestnet: true, appID, delegate: { identityID: delegateID, systemID: testSystemID },
  requestID, createdAt, expiryTime: createdAt.addn(600),
  encryptResponseToAddress: replyAddress,
  requiresSharedStorage: true,
  responseURIs: [ResponseURI.fromUriString(approvedHttps, ResponseURI.TYPE_POST)]
});
```

1. Pin the intended app, delegate revision and VRSCTEST system. Use a fresh
   compact identity-address request ID, a fresh Sapling reply recipient
   (`SaplingPaymentAddress`) and the builder's random 32-byte salt. Bind the
   intended user with `recipientConstraints` if known. Supply a realistic
   deadline in Unix seconds. Ten minutes above is an example. Without a gift
   the builder requires an expiry. With a gift the default is one day.
2. The builder creates an **unsigned template** with a delegate signature
   placeholder. It supplies a viewing channel by default. Set
   `appEncryption: false` to omit the channel while retaining encrypted delivery.
   Keep IDs identical in envelope, authentication and any channel. Use exactly
   the same reply address bytes in both locations. The two derivation indices
   must each be in 0–2147483647. A nonzero secondary index needs
   `secondaryDerivationID`. Never request spending keys. Mobile checks the
   [native user and system](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/src/utils/appAuthorization/channelScope.js)
   because channel derivation omits the system ID. Keep the app, delegate
   and user on the same system. Reject imported or mismatched scope.
3. For a funded offer, nest a BIP39 `SpendableKeyDetails` gift inside
   authorization. `offeredIdentities` assigns candidate roles STORAGE (1),
   AUTHORITY (2), REVOCATION (3) and RECOVERY (4). Reject duplicates and
   unsupported extra permission flags. Only storage offers may specify a
   different system in the codec. Keep all examples on VRSCTEST. Never add
   a top-level gift, backup, invoice, identity edit or storage discovery to
   this handshake. Protect every QR, link and saved copy as bearer material.
4. In an independently authorized app, use the delegate signer with the
   [client's signing contract](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/VerusIdInterface.ts#L3017-L3159).
   Validate the signed result with `validateAppAuthorizationRequest` and
   verify the actual signature and authority with `verifyGenericRequest`.
   The wallet bounds serialized requests at 64 KiB and nested gifts at
   32 KiB. [URI admission](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/src/sagas/deeplink.js)
   separately requires the **complete** `toWalletDeeplinkUri()` to be shorter
   than 2046 characters. Use that URI once as the QR content. Reduce scope
   or stop if oversized. Never truncate or send a gift to a shortening service.
5. Before display, protect the exact signed bytes, expiry, expected signer
   policy, one-time reply key and pending state locally. Use
   `request.getRawDataSha256(true)` for **authorization reply correlation**
   because it includes the delegate signature. Ordinary login uses
   `getRawDataSha256()`. The [operation ID](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/authorization/handshake.ts#L568-L620)
   is a different replay key. Reserve it durably before side effects.

## Wallet review, completion and retries

- Follow [Mobile's saved workflow](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/src/utils/appAuthorization/workflow.js).
  The wallet checks for its own shielded seed before paying setup fees.
  Keep that material in the wallet.
  Review the app and delegate, selected identity, current authorities,
  recovery and revocation, proposed storage writers, channel and funding.
  Inspect fees and resulting control before approval. Confirm any gift
  transfers and identity revisions before relying on them. A still-effective
  matching approval permits sign-in without another transaction or fee.
  A redundant gift may be left unclaimed. New setup and later storage writes
  can require funds. Never promise a free first connection.
- Enforce expiry at admission. A timely submission can confirm later.
  Resume from saved progress, check pending operations and current revisions
  before retrying. Retry notification independently of a write. Cancel
  before submission to avoid changes. After submission reconcile the result
  and use management controls for any revocation.
- Accept a bounded signed binary response over the chosen return path.
  Validate signer, system, app and exact request hash. The
  [authorization verifier](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/authorization/handshake.ts#L590-L621)
  checks the reply's request ID when present. Use
  [`client.verifyAppAuthorizationResponse(response, request, user, undefined, decryptDetails)`](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/VerusIdInterface.ts#L3417-L3430)
  against the retained request. The local decryptor returns descriptor bytes.
  Decode strictly, reject trailing bytes and unexpected details. **A verified
  response may report REJECTED or FAILED.** Proceed only on
  `AppAuthorizationOutcome.SUCCESS` with the required storage IDs, current
  authority and, if requested, the correlated encrypted channel detail.
  Decrypt and validate that nested result separately. Commit the outcome and
  consume the pending session atomically before acknowledging delivery.
- For [storage discovery](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/requests/validation.ts#L146-L171),
  set [`AuthenticationRequestDetails.FLAG_RETURN_STORAGE_IDENTITIES`](https://github.com/VerusCoin/verus-typescript-primitives/blob/a89f59a21f4735a9014a7a3a6c64b5d509b0d096/src/vdxf/classes/login/AuthenticationRequestDetails.ts#L50-L81)
  in the authentication detail's `flags`. The `returnStorageIdentities()`
  method reads the bit. Start a fresh, single-detail session and
  require matching IDs, app/delegate scope, encrypted reply recipient,
  signature and unexpired login. Require the request ID in this reply. Call
  `verifyAuthenticationStorageResponse(response, request, decryptDetails, user)`.
  Treat `undefined` as invalid and `[]` as a verified empty answer. Do not
  silently provision new storage on either result.
- On the **wallet side**, use [`verifyDelegatedGenericRequest`](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/VerusIdInterface.ts#L3287-L3309)
  with fresh authority reads and the [grant checks](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/authorization/grants.ts).
  Supply the selected user, effective records and `verifyUserControl` and
  `verifyStorageControl` callbacks. Without a signed authentication expiry,
  supply `verifyFreshness`. Use `getDelegatedStorageIdentities` to resolve
  a requested list. An ordinary browser cannot read a user's private grants
  from public RPC. It verifies the wallet's signed reply and current public
  authorities. Reject unsupported delegator profiles without fallback.
  Require a single complete effective grant covering user, app, delegate
  and applicable storage. Check signing-height, approved and current
  authority, expiry, revocation and user control. Never pool partial grants.
  Mobile [rechecks before releasing replies](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/src/utils/deeplink/validator/appEncryptionAuthorization.js).
  Keep experimental deeplinks enabled even for delegated login.

## Disconnect and recover

Under **Services → Connected Apps**, inspect the user, app, delegate and
systems. [Removing an instance](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/src/utils/appAuthorization/connectedApps.js)
withdraws the approval. Check [storage control](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/src/utils/appAuthorization/storageManagement.js)
separately. The wallet's `removeAccess` identifies an approval by app and
delegate IDs plus both systems. Reclaiming selected storage IDs removes
outside writers and dependent approvals. Verify that a shared ID is confirmed, active and
1-of-N with both app access and an independent usable user key before
trusting the connection. After reclaim, confirm the resulting keys,
threshold, recovery, revocation and remaining approvals. A management
entry can remain after a grant is removed.
Other instances must use the complete compatible storage set. Reject
conflicting or incomplete state. Never edit the wallet's protected credential
bucket through a [generic identity update](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/src/utils/appAuthorization/requestPolicy.js).
Rotate future access and invalidate sessions. Historical data and copies of
previously disclosed keys cannot be recalled.

## Offline plan review

```python
from verus_agent.mobile import review_request

plan = review_request(
    ["AuthenticationRequest", "AppAuthorizationRequest", "AppEncryptionRequest"],
    testnet=True, signed=True, app_or_delegator=True, encrypted_response=True,
    request_ids_match=True, created_at=100, now=110, expiry_time=700, salt_bytes=32,
    requires_shared_storage=True, app_encryption_recipient=True,
    same_encryption_recipient=True,
)
assert plan["errors"] == [] and plan["review_only"]
```

The read-only `verus.mobile.review_request` task takes these declarations.
For a gift supply only `gift_bip39=True` and integer `gift_bytes`. Optional
`request_bytes` describes the whole signed envelope. The review checks its
encoded URI length when supplied. For storage discovery use just authentication
and `return_storage_identities=True`, omitting setup and channel fields.
An [envelope salt](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/requests/validation.ts#L310-L319)
is optional on discovery. Only the initial authorization requires 32 bytes.

The reviewer conservatively treats `app_or_delegator=True` as experimental.
For a scoped login, supply `now` and `expiry_time` even without storage
discovery. [Delegated authentication](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/VerusIdInterface.ts#L3318-L3335)
requires a current signed expiry. For ordinary authentication, provide
`now` when declaring an expiry. [Mobile](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/src/utils/deeplink/validator/authenticationRequestValidator.js)
rejects authentication at or beyond the expiry second. The local reviewer
also rejects future creation times for these checks.
These checks cannot inspect payloads, verify grants, create links for app
authorization, sign, provision storage or enable any wallet operation.

## Other tester changes

The release allows deletion of registration tracking at any stage. Verify
chain state separately before restarting. Uncertain Electrum broadcasts no
longer hold up later sends. Reconcile the original transaction before retry.
Verification focuses on the inputs being spent. Gift funding and claims
skip outputs that one key cannot spend, so recompute eligible totals. New
test profiles receive a private Z address by default. Check the selected
profile and sync before using it. Errors and Verus dependencies also changed.
