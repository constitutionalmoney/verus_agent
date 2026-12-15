# Review a Verus currency definition

Source review on 2026-12-15. Start with the [community options reference](https://wiki.autobb.app/concepts/currency-options-reference),
then use the v1.3.0-1 [definition constants](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/pbaas/crosschainrpc.h#L533-L610),
[constructor](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/pbaas/crosschainrpc.cpp#L657-L1150),
[IsValid](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/pbaas/crosschainrpc.h#L1211-L1244) and
[definition RPC](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L13594-L14190). The wiki reports
DeFi restrictions and a failed December 11 VRSCTEST definition. See
[the upgrade and cleanup timeline](PROTOCOL_V1.3.md) before relying on
availability. All examples below are offline synthetic drafts.

## Pick the kind first

Combine distinct flags with bitwise OR. Inspect with `options & bit`.
Adding a repeated flag silently changes its meaning. The known mask is
`0x1fff`. The agent uses the names below without the source's `OPTION_` prefix.

| Bit | Source name | Builder implication |
|---:|---|---|
| 1 | FRACTIONAL | Reserve-based pricing. Pair with TOKEN and specify reserves. |
| 2 | ID_ISSUANCE | Restricts child issuance to the controlling ID. The RPC help calls this IDRESTRICTED. Leave clear for permissionless issuance. |
| 4 | ID_STAKING | Identity-based staking flag. Confirm chain support separately. |
| 8 | ID_REFERRALS | Enables referral fee arithmetic. |
| 16 | ID_REFERRALREQUIRED | Requires a referrer. Configure rewards separately. |
| 32 | TOKEN | Non-native currency. Omit mining and staking reward eras. |
| 64 | SINGLECURRENCY | The enum names this flag, but `definecurrency` help marks it reserved and invalid. Avoid on new drafts. |
| 128 | GATEWAY | External system routing and launch-node requirements. |
| 256 | PBAAS | Native chain with a reward schedule. No token, fractional or ID-disabled combination. |
| 512 | GATEWAY_CONVERTER | Designated converter. Check parent, co-launch and reserve requirements. |
| 1024 | GATEWAY_NAMECONTROLLER | Moves gateway naming control. Inspect the parent system. |
| 2048 | NFT_TOKEN | Single-unit tokenized control of the root ID. Implies no child IDs. |
| 4096 | NO_IDS | Disables ID issuance under this currency. |

**Examples.** `32` is a token, `33` a fractional token, `40` a referral token,
`41` a fractional token with referrals, and `264` a PBaaS chain with referrals.
Add `2` only when restricted issuance is intended. `16384` and `32768` fall
outside this mask. Do not reuse the older Python prototype's values.

## Keep the two protocol fields separate

The [source enums](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/pbaas/crosschainrpc.h#L590-L610) and
[parser](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/pbaas/crosschainrpc.cpp#L765-L809) disambiguate duplicated
descriptions in RPC help. Both default to 1.

| Value | `proofprotocol` | `notarizationprotocol` |
|---:|---|---|
| 1 | `PROOF_PBAASMMR`, Verus MMR proofs | `NOTARIZATION_AUTO` |
| 2 | `PROOF_CHAINID`, ID-controlled proof and centralized supply permissions on eligible tokens | `NOTARIZATION_NOTARY_CONFIRM`, specified notaries |
| 3 | `PROOF_ETHNOTARIZATION`, Ethereum proof path | `NOTARIZATION_NOTARY_CHAINID`, chain identity controls notarization/imports |

A namespace alone is no reason to grant centralized issuance. Local PBaaS
launch rejects proof 2. An Ethereum mapping must satisfy the mapped-token,
system, zero-supply and conversion restrictions in the
[RPC validation branch](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L13664-L13703).
Changing a number cannot establish bridge readiness. For named notaries use
distinct IDs and an attainable strict majority. Notarization mode 3 with a
list requires exactly the chain ID. Keep a controller, notary and allocation
recipient separate unless the design deliberately assigns those roles.

## Draft, review, then qualify

```python
from verus_agent.currency_review import review_currency

draft = {
    "name": "Synthetic", "options": 41, "proofprotocol": 1,
    "currencies": ["VRSCTEST", "ExampleReserve"],
    "weights": [3, 2], "initialcontributions": ["30", "20"],
    "initialsupply": "100", "idregistrationfees": "0.00000101",
    "idreferrallevels": 3,
}
review = review_currency(draft)
assert not review["errors"]
assert review["id_fee_units"]["referred"] == 80
```

The read-only task `verus.currency.review` takes `{"definition": draft}`.
Invalid masks, protocols and referral depth raise input errors. Inspect
`errors` and `notes` on a completed review. A successful task only means
the check ran. The checker does not query or resolve identities, evaluate
an arbitrary blockchain definition, construct a transaction or authorize it.
As an offline policy, choose an explicit kind, use plain decimal amounts
with up to eight decimal places, and avoid literal VRSC system or reserve
names. Name checks cannot identify a network from an arbitrary address.

1. Resolve the existing name and parent on the intended chain. Check root
   control, whether it is revoked, and active or pending currency use.
   Inspect exact system and launch IDs. Resolve every reserve to a distinct
   canonical ID, even when different names appear unique locally.
2. For a fractional token, include the launch currency and live eligible
   reserves in a stable order. The offline checker requires the literal
   VRSCTEST name. Match all supplied parallel arrays to that order. Include
   positive `initialsupply` and explicit positive `initialcontributions` per
   reserve. Use nonnegative preconversion bounds with minimum ≤ maximum.
   A minimum does not fund a contribution. Avoid `conversions` on fractional
   definitions. Fixed rates apply to nonfractional conversions.
3. Relative `weights` normalize against their sum. Omit for equal weights.
   Explicit weights are scaled by 10^8 then read as signed 32-bit integers.
   Use small ratios such as 3 and 2. The last entry receives the remainder.
   Confirm the [effective 5% minimum](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L13852-L13960)
   after discounts, carve-outs, converter issuance and preallocations. The
   offline check covers initial ratios only. At 20 reserves there is no
   margin for dilution. A basket purchase does not pay automatic dividends.
4. For a native chain use `eras` even for zero rewards. The
   [parser](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/pbaas/crosschainrpc.cpp#L1186-L1273)
   truncates beyond [three eras](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/komodo_defs.h#L5).
   Specify block time in seconds (10–120) and explicit integer rewards in
   base units, from zero through 100,000 coins per block. Include valid
   initial `nodes` in private operator configuration. The prototype requires
   explicit fixed rates for native preconversions and never infers notaries
   from a preallocation recipient. A fractional gateway converter
   needs a separate definition under the new system, including both the
   launch and native reserve at 10% or more each in the
   [co-launch check](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L14357-L14383).
5. [definecurrency](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L14863-L14887) builds `tx`
   and `hex` and can return a partial signature. Never infer broadcast from a
   locally computed txid. Require independent review, complete signatures,
   confirmation and current definition readback in any future integration.
   The agent keeps launch, converter and PBaaS tasks blocked.

## Registration fees and referrals

Use [CCurrencyDefinition fee methods](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/pbaas/crosschainrpc.h#L1368-L1411)
with nonnegative integer base units (10^8 per whole unit). With bit 8 set
and level count `L` from 0 to 5 (default 3), the base referred price is
`floor(F × (L + 1) / (L + 2))` and each referral share is
`floor(F / (L + 2))`. The registrant discount is full price minus referred
price. For 101 units at three levels this gives price 80, discount 21 and
share 20. Without bit 8 the base price stays full and the reward is zero.
Bit 16 independently controls referral requirements.

These formulas describe methods, including at zero levels. They do not prove
a referral is usable or paid. Check actual parent eligibility, referral
chain, fee currency and conversion state in [registration](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L15472-L15547)
and [payout handling](https://github.com/VerusCoin/VerusCoin/blob/8c6b11a0fb6a7b14836ec194d8e19f63f273de6d/src/rpc/pbaasrpc.cpp#L15777-L15950).
Do not budget every unfilled share as miner income, a burn, or treasury
revenue. Keep application fees, network fees and simulations separate.
