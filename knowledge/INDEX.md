# Verus developer knowledge

Builder guidance refreshed 2026-12-22. Target **1.3.0-3** for cleanup.
The daemon connectivity floor remains **1.3.0-1**. The December 21
restoration target does not establish DeFi availability.
Earlier wallet and community snapshots retain their dated evidence.

| Topic | Reference | Purpose |
|---|---|---|
| `protocol` | [Verus v1.3 through v1.3.0-3](PROTOCOL_V1.3.md) | Connectivity floor, critical hardening, cleanup, VerusHash 2.3, bridge and local Testnet checks |
| `currency` | [Currency options](CURRENCY_OPTIONS.md) | Definition flags, protocols, reserves, ID fees and offline draft review |
| `qr` | [QR requests](QR_REQUESTS.md) | Meyse, BuildWithDreams, Valu showcase, supported wallet details and callback checks |
| `mobile` | [Mobile v1.1.1-1](MOBILE_V1.1.1-1.md) | App Authorization, delegation, storage discovery, encrypted channels, Connected Apps and offline review |
| `mobile_v1_1_1` | [Mobile v1.1.1](MOBILE_V1.1.1.md) | November VerusID lifecycle, local uploads, App Encryption authentication, read batching |
| `mobile_store` | [Mobile v1.1.0-21](MOBILE_V1.1.0-21.md) | October store snapshot, typed deeplinks, responses, gift cards and supported subsets |
| `sdk` | [SDK and primitives](SDK_AND_PRIMITIVES.md) | December heads, wallet and QR project pins, API changes and historical 1.2.18 research |
| `dream` | [DREAM apps](DREAM_APPS.md) | Serverless architecture, custody, storage choices and request lifecycle |
| `zdar` | [Zdar browser chat](ZDAR.md) | Testnet example, gift setup, MLS, relay privacy, browser membership and recovery |
| `resources` | [Bootstrap and treasury](BOOTSTRAP_AND_TREASURY.md) | Browser bootstrap discovery and explicitly simulated economics |
| `community` | [Community projects](COMMUNITY_PROJECTS.md) | The 20 requested discussions, linked resources, activity, reusable examples and limits |

Read without initialization or network access:

```python
from verus_agent.knowledge import get_knowledge

mobile_reference = get_knowledge("mobile")
request_guide = get_knowledge("qr")
```

The agent task capability `verus.knowledge.get` accepts `topic` and returns
this same content. The four read-only tasks here work offline through
`process_task` and the task runner. Activation and runner allowlists still
apply. Ordinary startup and network tasks require Testnet initialization.
Knowledge files ship in the wheel.

Use `verus.mobile.capabilities` to discover wallet features and local limits.
For synthetic input the read-only tasks `verus.currency.review` and
`verus.mobile.review_request` return findings without RPCs. Check their
`errors` lists. Neither task generates a link or authorizes a transaction.

Evidence labels used throughout:

- **Source fact:** observed in a release, pinned source, or live public page.
- **Community report:** author statements or demonstrations; not independently
  reproduced by this change.
- **Operator policy:** this repository's Testnet, privacy, and human approval rules.
- **Proposal/inference:** a suggested integration design, not an upstream guarantee.
- **Unverified/unavailable:** an explicit gap, not proof of absence.

The December tester release is **v1.1.1-1**, available as an Android APK and
announced for iOS TestFlight. On November 15, Google Play showed
`1.1.0-21` and Apple showed public marketing version `1.1.0`. The October
store notes use GitHub source `v1.1.0-20`. None of these source references
establish binary equivalence or device-level acceptance.

Keep all current activation and per-mutation approval controls. Examples use
synthetic values. Nothing here activates App Encryption, funds or claims a
gift card, writes an identity, signs data, downloads a bootstrap, deploys an
app, or uses Mainnet. Recheck pinned sources and exact device/build behavior
before a separately authorized implementation or external test.
