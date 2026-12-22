# Verus and PBaaS in December 2026

Checked 2026-12-22. **Target v1.3.0-3 or later** for Verus and all PBaaS
chains, especially infrastructure, miners and stakers. The
[cleanup release](https://github.com/VerusCoin/VerusCoin/releases/tag/v1.3.0-3)
reaffirms **v1.3.0-1** as the minimum for connectivity. That remains the
agent's version gate. Passing it alone cannot demonstrate cleanup readiness.
The last announced restoration target was **2026-12-21 19:00 UTC**.
Majority adoption, restoration, DeFi and bridge status remain unverified.

## Release history and consequences

| Date (UTC) | Evidence | What builders should change |
|---|---|---|
| December 1 | [CLI v1.3.0](https://github.com/VerusCoin/VerusCoin/releases/tag/v1.3.0), [Desktop](https://github.com/VerusCoin/Verus-Desktop/releases/tag/v1.3.0), [Desktop Testnet](https://github.com/VerusCoin/Verus-Desktop/releases/tag/v1.3.0-testnet) | The initial mandatory release covered protocol hardening, robustness, conversion math, bridge cleanup and proof of work. Treat the extensive testing and security assessments as release-team reports. Continue negative, boundary and interoperability testing. |
| December 4, 19:00 | [Activation constant](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/pbaas/crosschainrpc.h#L1937-L1940), [initialization](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/init.cpp#L1324), [hash version](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/crypto/verus_clhash.h#L76) and the December 4 community notice | VerusHash 2.3 uses solution version 9. The notice reported activation, blocks arriving, a mining participation drop and a difficulty adjustment lag. Older mining software cannot produce compatible blocks. Use observed height and confirmation depth in workflows. Never use a fixed wait as confirmation. |
| December 12 | [CLI v1.3.0-1](https://github.com/VerusCoin/VerusCoin/releases/tag/v1.3.0-1), [Desktop](https://github.com/VerusCoin/Verus-Desktop/releases/tag/v1.3.0-1), [Desktop Testnet](https://github.com/VerusCoin/Verus-Desktop/releases/tag/v1.3.0-1-testnet) | Further consensus validation, robustness and cleanup fixes made the revision mandatory. The release reports about half the daemon memory usage in typical cases and over tenfold validation or connection improvements in some cases. Benchmark the target workload before sizing infrastructure. |
| December 16 | [CLI v1.3.0-2](https://github.com/VerusCoin/VerusCoin/releases/tag/v1.3.0-2), [Desktop](https://github.com/VerusCoin/Verus-Desktop/releases/tag/v1.3.0-2), [Desktop Testnet](https://github.com/VerusCoin/Verus-Desktop/releases/tag/v1.3.0-2-testnet) | Critical security hardening after further testing. The notice called for majority adoption of -2 before the revised December 18 target. |
| December 20 | [CLI v1.3.0-3](https://github.com/VerusCoin/VerusCoin/releases/tag/v1.3.0-3), [Desktop](https://github.com/VerusCoin/Verus-Desktop/releases/tag/v1.3.0-3), [Desktop Testnet](https://github.com/VerusCoin/Verus-Desktop/releases/tag/v1.3.0-3-testnet) | A cleanup rehearsal led to another revision. The notice moved the target to December 21 and called for a majority on -3 or later for successful cleanup. |

**Schedule.** The original December 17 target from -1 and the December 18
target from -2 were superseded. All three notices used 19:00 UTC. This
leaves the December 4 hash transition unchanged. The [tagged window
constants](https://github.com/VerusCoin/VerusCoin/blob/09f8bfa13d9ecc22133b29537c576e8c30af8a18/src/pbaas/crosschainrpc.h#L1937-L1940)
and [chain-time checks](https://github.com/VerusCoin/VerusCoin/blob/09f8bfa13d9ecc22133b29537c576e8c30af8a18/src/coins.cpp#L118-L135)
are separate from announcement dates. No live chain status was sampled.

**Release-team observations for -3.** Some machines loaded the daemon over
ten times faster, from over fifteen minutes to under a minute, without added
memory. The internal CPU miner reportedly improved about 2.5 times across
Intel, AMD and ARM including Apple silicon. Gains vary. Benchmark startup,
sync and confirmation latency separately. The team also reported slower
wallet growth, more efficient staking and some old wallets shrinking to
roughly one quarter after migration. Wallet export and import involve secret
material. Do not automate them or infer a need to migrate from a size metric.
No node, miner or wallet was changed or benchmarked.

**Community software.** The December 4 notice referenced
[ccminer](https://github.com/monkins1010/ccminer), [community builds](https://github.com/Oink70/ccminer-verus/releases#release-v3.8.3a-CPU_verushash2.3),
[VAIM](https://github.com/hellcatz/vaim/releases), [ARM per-core ccminer](https://github.com/zzpajk/ccminer-ARM-percore)
and [Primo ARM](https://primolab.dev/). These links record provenance only.
No binaries, performance, integrity or pool compatibility were qualified.
Mining and staking remain outside agent write authority.

## What a version check proves

**Source fact.** [getinfo](https://github.com/VerusCoin/VerusCoin/blob/09f8bfa13d9ecc22133b29537c576e8c30af8a18/src/rpc/misc.cpp#L111-L145) exposes two values.
`VRSCversion` comes from [VERUS_VERSION](https://github.com/VerusCoin/VerusCoin/blob/09f8bfa13d9ecc22133b29537c576e8c30af8a18/src/version.h#L39), which is
`1.3.0-3` at this tag. Numeric `version` comes from
[CLIENT_VERSION](https://github.com/VerusCoin/VerusCoin/blob/09f8bfa13d9ecc22133b29537c576e8c30af8a18/src/clientversion.h#L18-L59), a different version series.
A numeric value such as `2000753` cannot prove this Verus release. The
[Desktop Testnet build](https://github.com/VerusCoin/Verus-Desktop/releases/tag/v1.3.0-3-testnet)
uses distinct profiles and settings. Its label alone cannot identify the
connected daemon.

**Agent policy.** The local CLI passes [`-testnet`](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/komodo_utils.h#L1735-L1754)
on every invocation, including the initial network check. For both CLI and
HTTP, startup and the fresh pre-write check require
`testnet: true`, the exact VRSCTEST `chainid` and a parseable `VRSCversion`.
The [Meyse lab](https://github.com/Meyse/verus-identity-update-qr-creator-main/blob/8d8fe16da54140c88d21799b32edeb7b84e5c781/credential-lab/src/rpc.ts#L48-L58)
also checks the chain ID. An absent version suffix means
revision zero. Reject `1.3.0`, `1.3.0-0`, old releases, numeric-only replies
and ambiguous strings. Higher versions still require project qualification.
Before a write, require positive peers and height, with blocks at least the
reported positive longest chain. The version check says nothing about a
specific chain's feature gates. In an application, also compare the returned
chain ID with the intended VRSCTEST system and check the target currency,
identity namespace and wallet network.

## Restoration, conversion and bridge state

- The [v1.3.0 notes](https://github.com/VerusCoin/VerusCoin/releases/tag/v1.3.0)
  describe iterative reconciliation of conversion and via prices from the
  cleanup transition. The [reserve code](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/pbaas/reserves.cpp)
  branches on chain time. For read-only quotes use `estimateconversion` on
  the intended system, keep the input, route, fees, observation height and
  output together, and discard stale estimates. A quote, local reserve
  calculation or token balance cannot guarantee a fill.
- For **new** fractional definitions the release describes up to 20 reserves
  after cleanup, previously 10. [Source limits](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/pbaas/crosschainrpc.h#L533-L539)
  and [definition checks](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L13852-L13960) include a 5%
  floor after launch adjustments. See [currency review](CURRENCY_OPTIONS.md).
- [Window logic](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/coins.cpp#L118-L135) separates the chain-time
  threshold from an open cleanup window. The latter excludes Testnet and
  checks an early-close override. Even the tagged December 23 end constant
  is not a service restoration promise. [Network controls](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/pbaas/pbaas.cpp)
  include a separate DeFi disable key. The [community wiki](https://wiki.autobb.app/concepts/currency-options-reference)
  reports a rejected VRSCTEST definition on December 11. Treat that as dated
  evidence. Stop on a disabled or indeterminate operation and retain a draft.
- December 1 described vote support without the final Ethereum contract
  upgrade hash. It directed CLI users to [Bridgekeeper](https://github.com/VerusCoin/Verusbridgekeeper)
  and reported a bundled GUI update. Check subsequent signed release and
  contract evidence independently. Never derive a vote, bridge destination
  or contract selection from an old address table. This agent has no enabled
  bridge, currency launch or conversion task.

## Development checks

1. Offline, use synthetic request plans, definition reviews and mock receipts.
   Include the old version, wrong system, paused feature, stale height,
   duplicate callback and unknown outcome cases.
2. For a separately authorized local Testnet read, check the running daemon
   with `verus -testnet getinfo` or its configured local CLI equivalent.
   Compare `VRSCversion`, network, target system, peers and synchronization.
   Keep node RPC private. Never expose it to a browser or emulator.
3. On an authorized Android emulator use a disposable Testnet wallet and
   approved HTTPS app callback. Verify the installed build, experimental
   setting, visible review, cancellation, expiry and exact callback bytes.
   Test the [QR workflow](QR_REQUESTS.md) separately from daemon health.
4. Only `verus.identity.update` and `verus.currency.send` have eligible agent
   mutation contracts. Require project activation and exact human approval
   for each. A send needs terminal operation success and a txid. An identity
   update needs current-state readback. Check chain inclusion and confirmations
   independently. Never resubmit an unknown result blindly.
