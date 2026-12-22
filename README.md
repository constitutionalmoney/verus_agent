# Verus Blockchain Specialist Agent

`verus_agent` 0.5.0 is an executable Python 3.11 Verus specialist agent plus
research and reference material. Source modules implement local CLI and HTTP
JSON-RPC backends, VerusID, currency, storage, authentication, mobile, MCP,
provenance, and optional integrations. Markdown proposals and files under
`Extras/` are not proof that a feature is implemented or safe to activate.

This is a public repository. Treat commits, history, issues, pull requests,
logs, and artifacts as public. Never add secrets, wallet material, identities,
balances, real participant/client data, private endpoints, infrastructure
details, or unpublished/reconstruction-enabling intellectual property.

## Safety state

- VRSCTEST is the only accepted network. Mainnet configuration is rejected.
- The built-in activation stage is `read_only`. Swarm registration, MCP,
  marketplace, IP protection, and swarm security default off.
- Initialization requires `getinfo.testnet` to be true, the VRSCTEST `chainid`, and `VRSCversion`
  at least [1.3.0-1](https://github.com/VerusCoin/VerusCoin/releases/tag/v1.3.0-1),
  reaffirmed by the [1.3.0-3 cleanup release](https://github.com/VerusCoin/VerusCoin/releases/tag/v1.3.0-3).
  Target 1.3.0-3 or later. Numeric `version` alone cannot prove the Verus release.
  See [the December 21 target and restoration status](knowledge/PROTOCOL_V1.3.md).
- Every new mutation re-checks Testnet, the version floor, peer connectivity,
  and synchronization immediately before dispatch.
- Raw RPC dispatch is limited to reviewed read-only methods. Every other RPC
  requires a scoped mutation context.
- Default runner allowlists contain reads only. Allowlist membership is not
  human approval.
- `verify_only` is observability, not authorization enforcement. MCP safeguards
  apply only while MCP is enabled, connected, and selected for a capability.

Only `verus.identity.update` and `verus.currency.send` currently implement the
complete Testnet write contract. They remain disabled until a project selects
`testnet_write` and supplies an exact local approval and durable outbox. All
other mutations fail closed through task dispatch. See
[`docs/CROSS_PROJECT_ACTIVATION.md`](docs/CROSS_PROJECT_ACTIVATION.md).

## Correct mutation semantics

`updateidentity` replaces the current identity UTXO's `contentmultimap`
snapshot. The manager reads current state and preserves existing keys before
submitting additions, executes identity writes serially, and requires
current-state readback. Historical aggregation and explicit
`contentmultimapremove` actions are separate behavior.

`sendcurrency` returns an operation ID, not a completed transaction ID. The
manager polls `z_getoperationstatus`; success requires a terminal `success`
state and the resulting txid. A timeout, failure, cancellation, or missing txid
is not reported as success.

## Install

Python 3.11 is required. Runtime and test dependencies are resolver-locked with
hashes.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --require-hashes -r requirements.build.lock
python -m pip install --require-hashes -r requirements.runtime.lock
python -m pip install --no-build-isolation --no-deps .
```

For development tests, use `requirements.test.lock` instead. `pyproject.toml`
is the packaging manifest, `uv.lock` is the complete resolution record, and the
two exported requirements files are the pip/runtime inputs.

Optional MCP servers require a patched Node.js runtime and `npx` on the same
configured PATH. `.nvmrc` selects 22.23.4; supported security floors are 22.23.4,
24.22.1 and 26.12.1 within their respective release lines. Startup rejects older,
unknown-major and prerelease builds before starting an MCP server. These floors
address the [October 2026 Node.js security release](https://nodejs.org/en/blog/vulnerability/october-2026-security-releases)
and must be reviewed for later security releases. MCP remains disabled by default.

## Connecting an existing application

The default application namespace is `verusagent`. To read existing project
records or generate compatible wallet payloads, set `VERUS_APP_NAMESPACE` to
that project's original lowercase namespace in the private environment before
starting Python or Compose. Restart the process after changing it. For example,
`example` selects `vrsc::example.storage.chunk`, the `example_purchase` wallet
memo field, and the `example.` marketplace discovery prefix. The same namespace
applies to reads and writes. Existing blockchain records retain their original keys.

For optional swarm registration, set `VERUS_SWARM_REGISTRATION_ENABLED=true`
and point `VERUS_SWARM_COORDINATOR_URL` to your coordinator. The WebSocket
setting is `VERUS_SWARM_WS_URL`. Update existing launch scripts to use these
setting names. PBaaS and currency launch prototypes remain blocked.

## Read-only runner

The smoke command initializes the agent and calls `getinfo` on an external
Testnet API or configured local daemon. Run it only with explicit authorization
for that external access.

```powershell
verus-agent --network testnet smoke
```

Read-only task example:

```powershell
verus-agent --network testnet task `
  --task-id synthetic-read-001 `
  --capability verus.identity.get `
  --params-json '{"name":"Synthetic@"}'
```

Do not place approval records or secrets in `--params-json`. Mutation approval
is supplied only by an untracked local file and must match the task ID,
capability, network, idempotency key, RPC method, and short validity window.

## Offline builder reviews

The task runner can read bundled knowledge, list Mobile capabilities and
review synthetic currency and Mobile plans without starting a daemon.
The runner allowlist and the agent activation profile still apply.

```powershell
verus-agent task --task-id reference-001 --capability verus.knowledge.get --params-json '{"topic":"dream"}'
verus-agent task --task-id reference-002 --capability verus.mobile.capabilities
```

Use the [QR guide](knowledge/QR_REQUESTS.md), [currency reference](knowledge/CURRENCY_OPTIONS.md)
and [file-by-file comparison](docs/QR_SOURCE_REVIEW.md) to select a workflow.
The following checks run without a wallet or daemon.

```python
from verus_agent.currency_review import review_currency
from verus_agent.mobile import review_request

token = review_currency({"name": "Synthetic", "options": 40, "idregistrationfees": "1"})
plan = review_request(["IdentityUpdateRequest"], signed=True, testnet=True,
                      height=100, expiry_height=105)
```

The corresponding read-only tasks are `verus.currency.review` (pass
`definition`) and `verus.mobile.review_request` (pass `detail_types` and the
keyword arguments above). Check `errors` even when task dispatch succeeds.
These checks cover draft structure. They cannot verify a signature, resolve
chain state, activate a wallet or submit a transaction.

## Verus developer knowledge and Mobile v1.1.1-1

Start with the [knowledge index](knowledge/INDEX.md). The
[December tester guide](knowledge/MOBILE_V1.1.1-1.md) covers App Authorization,
shared storage, delegated login and revocation for the GitHub APK and announced
iOS TestFlight release. Use [DREAM](knowledge/DREAM_APPS.md) to structure
a serverless client and [Zdar](knowledge/ZDAR.md) to trace a Testnet example.
The [November identity guide](knowledge/MOBILE_V1.1.1.md) and October
store snapshot `v1.1.0-21` remain available.

Read the bundled references offline, without daemon initialization:

```python
from verus_agent.knowledge import get_knowledge

reference = get_knowledge("mobile")
architecture = get_knowledge("dream")
example = get_knowledge("zdar")
```

The read-only `verus.knowledge.get` task capability returns the same content.
`verus.mobile.capabilities` lists features and `verus.mobile.review_request`
checks synthetic connection plans offline. App Authorization stays review-only.
Mobile helpers wrap already encoded Testnet payloads; they do not sign,
simulate wallet approval, or prove on-chain completion. See
[`verus-mobile-integration.md`](verus-mobile-integration.md). The earlier
1.2.18 research is historical. Live interoperability remains unverified.

## Validation lanes

Mock-based unit and integration tests do not require a daemon:

```powershell
python -m pip install --require-hashes -r requirements.test.lock
python -m pip install --no-deps .
pytest tests/ -m "not upstream_contract"
```

Upstream source-contract tests require a current checkout at
`./verus-typescript-primitives`:

```powershell
pytest -m upstream_contract
```

Set `VERUS_TYPESCRIPT_PRIMITIVES_ROOT` to use a separately inspected checkout
outside this repository without copying or linking it into the package.

An all-skipped run provides no upstream validation. Active CI
checks out the upstream repository before running this lane. External Testnet
smoke is a separate manual GitHub workflow with an environment approval gate;
it is not a unit test.

## Standalone container and deployment

`Dockerfile` defines a pinned, non-root standalone runtime image.
`docker-compose.verus-agent.yml` remains a local/runtime compose file with no
`build:` section. Neither is an authorized Dokploy deployment contract.

No deployment is performed or authorized by this repository update. Feature
branches and worktrees are never deployed. Dokploy remains blocked because no
reviewed repository-specific deployment compose exists. See `AGENTS.md` for the
complete source/SHA/merge/secrets contract.
