# SDK commits, wallet pins and daemon compatibility

## December 22, 2026 connected apps

Mobile v1.1.1-1 [manifest](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/package.json) and
[pnpm lock](https://github.com/VerusCoin/Verus-Mobile/blob/f1a7238845d3a32e724c9f62aab2a7845d762189/pnpm-lock.yaml) now resolve the three December
heads in the table below. [Zdar's lock](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/pnpm-lock.yaml) differs.

| Build | Identity client | RPC client | Primitives |
|---|---|---|---|
| Mobile v1.1.1-1 | `249b42de8da823318e8b20a4eaf515f9e8e3e68b` | `9bb548138948b2694fcf329f46bb702c0a2bae15` | `a89f59a21f4735a9014a7a3a6c64b5d509b0d096` |
| Zdar snapshot | `249b42de8da823318e8b20a4eaf515f9e8e3e68b` | `f3dcd552d6940422e875f8f657ee3d8e2097b37b` | `a89f59a21f4735a9014a7a3a6c64b5d509b0d096` |

Follow [Mobile setup and verification](MOBILE_V1.1.1-1.md) and the
[browser example](ZDAR.md). Use `createAppAuthorizationRequest` for
bootstrap. Round-trip both variants with the chosen library set, including
`appEncryption: false`, signature-inclusive response correlation and
rejection handling. Separately test encrypted storage discovery, authority
changes and invalid grants. These are source pins, with no device validation.
The November wallet and October compatibility records remain historical.

## December 15, 2026 builder snapshot

These projects resolve different dependency graphs. Pin a complete set, including
transitive copies. Distinct class instances can fail wallet or client
`instanceof` checks. See [QR interoperability](QR_REQUESTS.md) and the
[current daemon policy](PROTOCOL_V1.3.md). These are static source comparisons.

| Source | verusid-ts-client | verusd-rpc-ts-client | verus-typescript-primitives |
|---|---|---|---|
| [Meyse pnpm lock](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/pnpm-lock.yaml) | `e90be5cdabbe6a5917f0920d7c5d677161dad961` | `f3dcd552d6940422e875f8f657ee3d8e2097b37b` | `4e086099d9f0ee91e198c890a06b6caff046052e` |
| [BuildWithDreams Yarn lock](https://github.com/BuildWithDreams/verus-identity-update-qr-creator-main/blob/ea8621e2e17db7851fa3e9b74ca2fb046feae2d6/yarn.lock) | `cc125b540224bcc29a3eae763c1057389df77534` | `fff4dd8bd94432cd050ec41c5535a1f0233e5178` | `d5e3068021cfa83e3aae489403f4d63aad0c1a6c` |
| Official repository heads reviewed independently | [249b42d](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/package.json) | [9bb5481](https://github.com/VerusCoin/verusd-rpc-ts-client/blob/9bb548138948b2694fcf329f46bb702c0a2bae15/package.json) | [a89f59a](https://github.com/VerusCoin/verus-typescript-primitives/blob/a89f59a21f4735a9014a7a3a6c64b5d509b0d096/src/vdxf/classes/appencryption/AppEncryptionRequestDetails.ts) |

- The December ID client pins the December primitives but still requests
  RPC client `f3dcd55`. The RPC head changes its primitives pin. Keep
  the recorded wallet and example locks separate from these upstream heads.
- The December primitives use `secondaryDerivationID`,
  `hasSecondaryDerivationID()` and JSON `secondaryderivationid`. The
  QR builders and November Mobile pin use `derivationID`. The December
  wallet uses `secondaryDerivationID`. Map only at a versioned
  boundary before signing. Check the presence flag and secondary index after
  decoding on both sides. An ignored old property can change derivation
  scope. Never rewrite an already signed envelope.
- The December [ID client](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/VerusIdInterface.ts)
  adds separate app authorization and delegated verification surfaces. For
  compatible clients see the [handshake](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/authorization/handshake.ts)
  and [grant checks](https://github.com/VerusCoin/verusid-ts-client/blob/249b42de8da823318e8b20a4eaf515f9e8e3e68b/src/authorization/grants.ts).
  Use `verifyAppAuthorizationResponse` against the original request and user,
  `verifyDelegatedGenericRequest` for a delegated action with fresh authority
  and scope checks, and `verifyAuthenticationStorageResponse` for encrypted
  storage discovery. Require a complete grant, expiry or an appropriate
  freshness check, and current control. Never combine unrelated grants.
  These APIs do not add a validator to the November wallet or activate
  delegation, signing or storage access here.

### RPC argument and response checks

The December [RPC client](https://github.com/VerusCoin/verusd-rpc-ts-client/blob/9bb548138948b2694fcf329f46bb702c0a2bae15/src/VerusdRpcInterface.ts#L130-L234)
wraps results. Check errors before reading `result`. Its `request` overload
takes one request or an array. A custom single-request override needs a
separate batch override for arrays. Match each reply by ID, reject duplicate
or missing IDs and retry only safe reads. Keep dependent reads and writes
ordered. Check the selected endpoint for batch support.

- For one read-only [estimate](https://github.com/VerusCoin/verus-typescript-primitives/blob/a89f59a21f4735a9014a7a3a6c64b5d509b0d096/src/api/classes/EstimateConversion/EstimateConversionRequest.ts)
  use `client.estimateConversion({ currency, amount, convertto, via })`.
  Omit `via` for a direct route. The [daemon](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L7420-L7461)
  accepts one object or an array for the same basket. Multiple conversions
  in that one parameter are different from a JSON-RPC batch. Reject missing
  or nonnumeric output. Compare actual input and output IDs to the route.
- For [identity history by key](https://github.com/VerusCoin/verus-typescript-primitives/blob/a89f59a21f4735a9014a7a3a6c64b5d509b0d096/src/api/classes/GetIdentityContent/GetIdentityContentRequest.ts),
  resolve the qualified name through [getvdxfid](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/misc.cpp#L1623-L1648).
  Pass the unbound `vdxfid` as the sixth argument to
  `getIdentityContent(subject, 0, 0, false, 0, vdxfid)`.
  [The daemon binds the key](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L17755-L17919)
  and returns the aggregate in [identity.contentmultimap](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/core_write.cpp#L1815-L1848).
  A project using qualified lookups needs both read methods. The agent's
  single-value storage readers reject multiple matches. Use `getidentity`
  for the current UTXO before preparing a replacement.
- Keep [identity updates](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L16203-L16262)
  and definitions as JSON objects, [send outputs](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L11234-L11243)
  and [operation ID filters](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/wallet/rpcwallet.cpp#L7076-L7110)
  as arrays. Serialize structured values once at the subprocess boundary.
  A send must return an operation ID. Require the matching terminal success
  and a 32-byte transaction ID. Verify inclusion separately.

## Mobile v1.1.1 dependency set

The tagged [manifest](https://github.com/VerusCoin/Verus-Mobile/blob/d82d0e8ea457979778a857c9812b7aa29ebd0410/package.json)
and [lockfile](https://github.com/VerusCoin/Verus-Mobile/blob/d82d0e8ea457979778a857c9812b7aa29ebd0410/pnpm-lock.yaml)
agree on these versions. They are the wallet's source pins, not an assertion
about current library branch heads or independently qualified store binaries.

| Component | Mobile v1.1.1 pin | Integration use |
|---|---|---|
| VerusID client | [`e18701f69153c9eb81927a5c9dfff794bc974a26`](https://github.com/VerusCoin/verusid-ts-client/commit/e18701f69153c9eb81927a5c9dfff794bc974a26) | Reservation and registration construction, verification and signing; local crypto adapter for typed identity uploads. The pinned commit revises referral verification. |
| RPC client | [`f3dcd552d6940422e875f8f657ee3d8e2097b37b`](https://github.com/VerusCoin/verusd-rpc-ts-client/commit/f3dcd552d6940422e875f8f657ee3d8e2097b37b) | Match the new primitives. Pair with Mobile's read-specific VRPC planner/batcher rather than assuming arbitrary daemon batch support. |
| Primitives | [`d5e3068021cfa83e3aae489403f4d63aad0c1a6c`](https://github.com/VerusCoin/verus-typescript-primitives/commit/d5e3068021cfa83e3aae489403f4d63aad0c1a6c) | Typed registration, namespace and cost rules, revised App Encryption request fields. |

[Registration fixtures](https://github.com/VerusCoin/verus-typescript-primitives/blob/d5e3068021cfa83e3aae489403f4d63aad0c1a6c/src/__tests__/fixtures/identity-registration/README.md)
document daemon-derived parity coverage for names, reservations, identities,
registration policies and read responses. Use them as a reference for
synthetic offline tests; do not copy historical commitments or chain data into
this project. No daemon round trip or SDK JavaScript suite was run here.

For [App Encryption request bytes](https://github.com/VerusCoin/verus-typescript-primitives/blob/d5e3068021cfa83e3aae489403f4d63aad0c1a6c/src/vdxf/classes/appencryption/AppEncryptionRequestDetails.ts),
the primary derivation number is mandatory on the wire; optional
`derivationID` is followed by `secondaryDerivationNumber` (defaults to zero).
The detail's response-encryption address is distinct from the derived channel
address. Primitives permit an omitted response-encryption address, but Mobile
requires it. Verify fixed-byte fixtures for your exact version; do not
reinterpret or reserialize historic signed envelopes to migrate them. See
[the v1.1.1 guide](MOBILE_V1.1.1.md) for wallet checks and implementation paths.

## October source and daemon baseline

Public source inspected 2026-10-15. The clients retain old manifest version
numbers despite substantial changes. This section preserves the October
pins and daemon evidence; it is not the v1.1.1 dependency set.

| Component | Branch / package version | Commit |
|---|---|---|
| [verusid-ts-client](https://github.com/VerusCoin/verusid-ts-client/commits/master/) | master / 0.1.0 | `933e8f8da1a51b99ba7533701dddb9914b7a06b7` (2026-09-22) |
| [verusd-rpc-ts-client](https://github.com/VerusCoin/verusd-rpc-ts-client/commits/main/) | main / 0.1.0 | `e8ea8c21f8a3d845e20189440dcd820d16f00891` (2026-09-17) |
| [verus-typescript-primitives](https://github.com/VerusCoin/verus-typescript-primitives) | master / 1.0.0 | `3ffa9d77a3dd98c23fe4f66cf4368946906de780` (2026-09-17) |
| [VerusCoin v1.2.18](https://github.com/VerusCoin/VerusCoin/releases/tag/v1.2.18) | release, published 2026-09-17 | `d4cbace35e570b4ce0b2413ab018cafd779f13a9` |
| [VerusCoin master](https://github.com/VerusCoin/VerusCoin/tree/5ec1d83b16253aa56abda5588be76ce2d84dee8f) | master at inspection | `5ec1d83b16253aa56abda5588be76ce2d84dee8f` |

Both client manifests pin primitives `3ffa9d77...`; the ID client also pins
RPC client `e8ea8c21...` and BitGoJS
`2d3240429b7664fb01ca3f0f9e1c2b6da803f68d`. Mobile's available `-20`
lockfile agrees on these three Verus library pins. Use exact reviewed commits
and a lockfile in a consuming TypeScript project. The October runtime floor was
`1.2.17-6`. The [December policy](PROTOCOL_V1.3.md) supersedes it.

## Locate the primitives compatibility update

[PR 45](https://github.com/VerusCoin/verus-typescript-primitives/pull/45)
merged 2026-09-11 as `7a7b01db697222cd68507a9dbf15f289615ea890`;
[content commit](https://github.com/VerusCoin/verus-typescript-primitives/commit/0e76a90ca7636571034c60f1139b932b5954a482)
is `0e76a90ca7636571034c60f1139b932b5954a482`. It updates protocol
compatibility and serialization consistency across descriptors, credentials,
partial sign data, identities, destination/script encoding, signatures,
CompactSize/VARINT and MMR proofs. Legacy `SignedSessionObject` construction
is disabled. Deserializers are single-use across `fromBuffer`, `fromDataBuffer`
and `fromBufferOptionalType`, including failed attempts: create a fresh object
for every new input or retry.

The subsequent [3ffa9d77 fix](https://github.com/VerusCoin/verus-typescript-primitives/commit/3ffa9d77a3dd98c23fe4f66cf4368946906de780)
uses the nested parser's returned offset in `DataResponseDetails.fromBuffer`
and preserves defined falsy ordinal values in `VdxfUniValue` (for example zero
and false). These changes matter for multi-detail response decoding.

**Qualification boundary:** this is the relevant compatibility work to review
for daemon 1.2.18, not proof of complete 1.2.18 binary interoperability.
The upstream [MMR fixture provenance](https://github.com/VerusCoin/verus-typescript-primitives/blob/3ffa9d77a3dd98c23fe4f66cf4368946906de780/src/__tests__/fixtures/mmr/veruscoin-v1.json)
names daemon **1.2.17-6**, protocol 170010. PR 45 does not declare complete
1.2.18 qualification. No upstream JS tests, daemon operations or round trips
were executed in this knowledge update.

Compare exact daemon [MMR serialization](https://github.com/VerusCoin/VerusCoin/blob/d4cbace35e570b4ce0b2413ab018cafd779f13a9/src/mmr.h)
and [PBaaS RPC source](https://github.com/VerusCoin/VerusCoin/blob/d4cbace35e570b4ce0b2413ab018cafd779f13a9/src/rpc/pbaasrpc.cpp)
when building fixtures. Do not silently reserialize historical signed bytes
using new serializers; review persisted payloads, hashes and signatures first.

## ID client migration

[October implementation](https://github.com/VerusCoin/verusid-ts-client/blob/933e8f8da1a51b99ba7533701dddb9914b7a06b7/src/VerusIdInterface.ts)
provides `createGenericRequest`, `createGenericResponse`, `signGenericRequest`,
`signGenericResponse`, `verifyGenericRequest` and `verifyGenericResponse`.
Old login and standalone invoice helpers are deprecated in favor of typed
details within GenericRequest/GenericResponse.

Notable commits to consult:

| Commit | Change and integration consequence |
|---|---|
| [379db177](https://github.com/VerusCoin/verusid-ts-client/commit/379db177d13c2a54334b77d77280fca33e4f9548), Sep 14 | Correct funded identity-output content map validation. Current-output entries and historical aggregates have different roles. |
| [e13438fe](https://github.com/VerusCoin/verusid-ts-client/commit/e13438fe4b79536b754649f62342b7c0b1123380), Jun 8 | Expose `createUnfundedCurrencyTransferTransaction`. |
| [2eec86c7](https://github.com/VerusCoin/verusid-ts-client/commit/2eec86c7f06d13c8b04ddc1473fce32c450d2a31), Jun 4 | Currency-transfer sweeps and fee fixes. |
| [dc8b7490](https://github.com/VerusCoin/verusid-ts-client/commit/dc8b74906f9fd8114bdf28cb4c813e96969fd58b), Jun 3 | Validate funded identity updates, sweep transactions and previous outputs. |
| [58a31a3a](https://github.com/VerusCoin/verusid-ts-client/commit/58a31a3a8ab024eeb615e4d46a780fae67c8889e), May 2 | Backup detail may precede authentication. |
| [8691941f](https://github.com/VerusCoin/verusid-ts-client/commit/8691941f814ae92353c34d176e799eda357d6745), May 2 | Backup detail validation. |
| [da5c2d8b](https://github.com/VerusCoin/verusid-ts-client/commit/da5c2d8b35af6c53b93f0f9ae5f83e6b699aadc2), Mar 2 | Explicit `acceptUnsigned` verification option. |

The September identity comparison rejects unexpected new content map entries
when omitted from a partial update and excludes the old per-transaction map
from unchanged-field comparison. Do not confuse that SDK funding validator
with the Python manager's current-state preservation policy, or copy an entire
historical aggregate into every new snapshot.

## RPC client migration

[September migration 58689ea5](https://github.com/VerusCoin/verusd-rpc-ts-client/commit/58689ea52500a6a6e4aa741e5d2ed41d7bc6ddd7)
and the pinned [compatibility README](https://github.com/VerusCoin/verusd-rpc-ts-client/blob/e8ea8c21f8a3d845e20189440dcd820d16f00891/README.md)
explain these source changes:

- ES2015 or newer target. Address UTXOs/deltas can be arrays or objects with
  chain information. Normalize the collection while preserving needed metadata.
- UTXO `isspendable` is boolean; `blocktime` can be absent. Mempool uses
  `timestamp` and `spending`, not confirmed-block fields.
- Currency/blockchain fields are conditional, offers can be `false`, and
  transaction templates can contain `hextx` or `hextxwithoutz`.
- Preserve omitted middle positional arguments; trim trailing omissions only.
  Do not recreate a `filter(x => x != null)` parameter builder.
- Public `signRawTransaction(hex, prevtxs?, sighashtype?, branchid?, privatekeys?)`
  maps keys to the daemon's third wire slot. Omitted keys and an empty list
  have different semantics.
- `fundRawTransaction` accepts hex alone or supported UTXO/change/explicit-fee
  combinations; unsupported combinations fail before transport.
- Nested MMR `signData` inputs use `serializedhex`/`serializedbase64` and
  `mimetype`. Use the actual current interfaces.
- Converter discovery resolves full definitions by unambiguous currency ID
  and preserves original converter records.
- `sendCurrency` normally returns an operation ID; templates are a separate
  mode. Poll terminal operation status and require the resulting transaction
  ID before claiming successful submission; confirmation/readback is separate.

[June fee3d2b2](https://github.com/VerusCoin/verusd-rpc-ts-client/commit/fee3d2b217c2b3b9f63da4527bb852e1cbc5edf2)
adds `getIdentitiesWithAddress`. March changes add API authentication and
transport overrides; `APIAuthData` and `RPCRequestOverride` are exported.
Use the matching transport for the locked client. The [October implementation](https://github.com/VerusCoin/verusd-rpc-ts-client/blob/e8ea8c21f8a3d845e20189440dcd820d16f00891/src/VerusdRpcInterface.ts)
documents the earlier signed-header and body formats. Never record actual auth data.

## Typed offline request preparation

Source-reviewed example; not compiled, signed or wallet-tested here. The
caller supplies synthetic valid Testnet request-ID address data. This builds
an unsigned scaffold; an authentication request must be authorized and signed
before delivery. No RPC is performed by this direct constructor.

```typescript
import { randomBytes } from "crypto";
import { BN } from "bn.js";
import {
  AuthenticationRequestDetails,
  AuthenticationRequestOrdinalVDXFObject,
  CompactIAddressObject,
  GenericRequest,
  ResponseURI,
} from "verus-typescript-primitives";

function prepareLogin(requestIdAddress: string, callback: string,
                      createdAt: number, expiresAt: number): GenericRequest {
  if (new URL(callback).protocol !== "https:") throw new Error("HTTPS required");
  const requestID = CompactIAddressObject.fromAddress(requestIdAddress, "VRSCTEST");
  return new GenericRequest({
    flags: GenericRequest.FLAG_IS_TESTNET,
    requestID,
    createdAt: new BN(createdAt),
    salt: randomBytes(16),
    responseURIs: [ResponseURI.fromUriString(callback, ResponseURI.TYPE_POST)],
    details: [new AuthenticationRequestOrdinalVDXFObject({
      data: new AuthenticationRequestDetails({requestID, expiryTime: new BN(expiresAt)}),
    })],
  });
}
```

Sources: [request](https://github.com/VerusCoin/verus-typescript-primitives/blob/3ffa9d77a3dd98c23fe4f66cf4368946906de780/src/vdxf/classes/request/GenericRequest.ts),
[authentication](https://github.com/VerusCoin/verus-typescript-primitives/blob/3ffa9d77a3dd98c23fe4f66cf4368946906de780/src/vdxf/classes/login/AuthenticationRequestDetails.ts),
[callback type](https://github.com/VerusCoin/verus-typescript-primitives/blob/3ffa9d77a3dd98c23fe4f66cf4368946906de780/src/vdxf/classes/ResponseURI.ts).
Request IDs are compact address objects, not arbitrary UUID JSON. Explicitly
select POST because `ResponseURI.fromUriString` otherwise defaults to redirect.
The HTTPS check is application policy, not enforcement by that constructor.

For separately authorized application signing, use `VerifiableSignatureData`
with explicit `DEFAULT_VERSION`, `isTestnet: true`, and compact `systemID` and
`identityID`; assign it to `request.signature`, then `request.setFlags()`.
Call `client.signGenericRequest(request, authorizedKey, verifiedIdentity,
verifiedHeight)`. Keep key access in the approved signing boundary. A scaffold
can set the signed flag before actual signature bytes exist: emit only after
signing succeeds. This signature does not approve the end user's wallet action.

Encode using `request.toWalletDeeplinkUri()`; parse with
`GenericRequest.fromWalletDeeplinkUri(uri)`. Verify via
`client.verifyGenericRequest(request, verifiedIdentity, expectedChainIAddress,
verifiedSignatureBlockTime)`. Unsigned acceptance defaults false. `createdAt`
is required for the signed-envelope time check. The `createGenericRequest`
convenience method may look up chain ID if it is omitted, even without signing.

Other exact detail constructors:

| Detail | Fields to review in pinned source |
|---|---|
| [IdentityUpdateRequestDetails](https://github.com/VerusCoin/verus-typescript-primitives/blob/3ffa9d77a3dd98c23fe4f66cf4368946906de780/src/vdxf/classes/identity/IdentityUpdateRequestDetails.ts) | `identity: PartialIdentity`, optional `requestID`, `expiryHeight`, `systemID`, `txid`, `signDataMap` |
| [UserDataRequestDetails](https://github.com/VerusCoin/verus-typescript-primitives/blob/3ffa9d77a3dd98c23fe4f66cf4368946906de780/src/vdxf/classes/data/UserDataRequestDetails.ts) | `flags`, `dataType`, `requestType`, hash-buffer `searchDataKey`, optional hash type/signer/requested keys/request ID |
| [DataPacketRequestDetails](https://github.com/VerusCoin/verus-typescript-primitives/blob/3ffa9d77a3dd98c23fe4f66cf4368946906de780/src/vdxf/classes/data/DataPacketRequestDetails.ts) | `flags`, `signableObjects`, optional `statements`, `signature`, `requestID` |
| [VerusPayInvoiceDetails](https://github.com/VerusCoin/verus-typescript-primitives/blob/3ffa9d77a3dd98c23fe4f66cf4368946906de780/src/vdxf/classes/payment/VerusPayInvoiceDetails.ts) | BN `amount`, typed `destination`, `requestedcurrencyid`, other invoice fields; second constructor argument defaults V4 |

Wrap each in its corresponding `...OrdinalVDXFObject({data: detail})`.
User-data type/request constants are scalar values, not bit flags. Mobile
supports only the subset in [the mobile guide](MOBILE_V1.1.0-21.md).
Data-packet signature bit is 8; transmittal bit 16 is rejected by Mobile.
Invoice flags use `detail.setFlags({isTestnet: true})` and, when appropriate,
`isBurnChangePrice: true`; set both intended flags together. Current
`TransferDestination` uses `destinationBytes`, not the older README's
`destination_bytes` example.

Order backup first, authentication next/first, provisioning/app encryption
after authentication, and at most one identity-update-or-invoice terminal
action last. Full detail validation is still required. Encrypted details use
one encrypted descriptor and flag 1024; a flag does not perform encryption.

## Verification work still required by a consuming implementation

Review fixed-byte round trips, fresh parser/failure behavior, falsy ordinals,
multi-detail offsets, signature hashes, MMR vectors, response encryption,
positional omissions and RPC unions. Then, with separate explicit authority,
validate on a qualified Testnet daemon at or above the [current floor](PROTOCOL_V1.3.md)
and the intended Mobile build and device.

Local `tests/test_primitives_upstream_contract.py` checks source strings for
FQN maps, remove actions 3/4, optional auth IDs and QR transport constants. It
does not establish those binary contracts or daemon compatibility. A skipped
contract lane is not a pass. No knowledge claim upgrades this lane's evidence.
