# QR creator source review

Static review on 2026-12-15 of [Meyse at 8d8fe16](https://github.com/Meyse/verus-identity-update-qr-creator-main/tree/8d8fe16da54140c88d21799b32edeb7b84e5c781)
and [BuildWithDreams at ea8621e](https://github.com/BuildWithDreams/verus-identity-update-qr-creator-main/tree/ea8621e2e17db7851fa3e9b74ca2fb046feae2d6).
Read the [implementation guide](../knowledge/QR_REQUESTS.md) and
[SDK comparison](../knowledge/SDK_AND_PRIMITIVES.md) for decisions and supporting links.

The two pinned Git trees contain 117 and 71 tracked files respectively.
All 132 distinct paths are listed below. M and B identify files unique to
one tree. Same means equal Git blobs in both (23 paths). Both means
different blobs at the same path (33 paths).

This inventory covers request routes, views, browser scripts, fixtures,
documents, tests, tool configuration, assets and dependency locks. Vendored
Yarn, images, fixture data and locks were classified by content and structure.
No third-party programs or test suites were executed. No credential values
are reproduced. The [public showcase](https://showcase.valu.earth/) was
checked using its HTML and eight linked static assets, without submitting
forms. The styles, examples, lab examples, result renderer and shell matched
M after line-ending normalization. Server-side parity is unknown.

| Path relative to the pinned tree | Trees | Purpose or integration finding |
|---|---|---|
| `.gitattributes` | Same | Text normalization for comparisons. |
| `.gitignore` | Same | Local and generated file exclusions. Keep operator configuration outside Git. |
| `.vscode/launch.json` | Same | Debug launch setup only. |
| `.vscode/settings.json` | Same | Editor appearance settings. |
| `.yarn/releases/yarn-classic.cjs` | B | Vendored Yarn runtime, inspected as a tooling artifact. No Verus protocol logic identified. |
| `.yarnrc.yml` | B | Local Yarn selection. |
| `LICENSE` | Same | MIT license text. No third-party code or assets imported. |
| `README.md` | Both | M describes the lab mount and examples. B describes signer callbacks. Check live code over setup prose. |
| `__tests__/FIXES.md` | Same | Historical test changes. No wallet acceptance evidence. |
| `__tests__/IMPROVEMENTS.md` | Same | Test coverage notes and reported outcomes. |
| `__tests__/README.md` | Same | Request test scope and running instructions. |
| `__tests__/dataPacket.test.js` | Same | Packet flag combinations, signable values and round trips. |
| `__tests__/examples.test.js` | M | M browser example flow, lab integration, recovery and route guards. |
| `__tests__/fixtures.js` | Both | Synthetic object inputs. B extends these for transaction tests. |
| `__tests__/fixtures/rpc-signdata.json` | M | Recorded MMR response structure for simulated signing. |
| `__tests__/genericRequest.test.js` | Same | Envelope order and detail combinations. Compare with the pinned ID client. |
| `__tests__/lab-public.test.js` | M | Hosted-mode page behavior with a fake daemon. |
| `__tests__/server.txSigningRoute.integration.test.js` | B | Express transaction route wiring and error paths. |
| `__tests__/txSigning.test.js` | B | Fixed-point parsing, service signature, time and custom envelope round trip. |
| `__tests__/txSigning.uiDefaults.test.js` | B | Transaction form defaults only. |
| `__tests__/userData.test.js` | Both | Search keys, flags and matrix of request types. Wider than Mobile acceptance. |
| `__tests__/userdatatestmobile.md` | Same | Historical User Data validation notes. Use the actual wallet validator for current support. |
| `config.js` | Both | Example daemon, signing and update inputs. B adds service signer configuration. Never copy values. |
| `credential-lab/.gitignore` | M | Local lab outputs and dependencies. |
| `credential-lab/.nvmrc` | M | Lab Node version selection. Independent of the Python agent MCP requirements. |
| `credential-lab/README.md` | M | Valu offer, share and compatibility scenarios. Distinguish provisional contracts from Mobile support. |
| `credential-lab/logos/euroid.png` | M | 96 by 96 PNG logo. Presentation asset only. |
| `credential-lab/logos/test1-gym.png` | M | 96 by 96 PNG logo. Presentation asset only. |
| `credential-lab/logos/test2-university.png` | M | 96 by 96 PNG logo. Presentation asset only. |
| `credential-lab/logos/test3-rail.png` | M | 96 by 96 PNG logo. Presentation asset only. |
| `credential-lab/logos/verification.png` | M | 96 by 96 PNG logo. Presentation asset only. |
| `credential-lab/package.json` | M | Lab CLI, tests and wallet comparison scripts. |
| `credential-lab/public/index.html` | M | Standalone form and response polling. Distinct from the shared EJS page. |
| `credential-lab/public/result.css` | M | Diagnostic result presentation. |
| `credential-lab/public/result.js` | M | Result rendering includes disclosed data. Keep private material out of logs. |
| `credential-lab/src/asks.ts` | M | Data type, title, issuer and requested leaf selection. |
| `credential-lab/src/attestation.ts` | M | Signed nested descriptors, MMR reconstruction, hidden-leaf salts and partial formatting. |
| `credential-lab/src/check.ts` | M | Hosted byte, binding, issuer and expiry checks. |
| `credential-lab/src/cli.ts` | M | Command dispatch for generation and verification. |
| `credential-lab/src/compat.ts` | M | Compares against a separately supplied wallet checkout and expectations. |
| `credential-lab/src/config.ts` | M | Hosting mode, paths and origin settings. No local values imported. |
| `credential-lab/src/keys.ts` | M | Standard and lab-specific derived VDXF keys. Match namespaces explicitly. |
| `credential-lab/src/logos-cli.ts` | M | Logo generation entry point. |
| `credential-lab/src/logos.ts` | M | Image construction and checks. No authority proof from a logo. |
| `credential-lab/src/make.ts` | M | Issues offers, share requests and deliberate negative cases. Stores manifests. |
| `credential-lab/src/mount.ts` | M | Maps integrated lab paths to the standalone handler. |
| `credential-lab/src/pass-format.ts` | M | Provisional pass convention. No protocol registration inferred. |
| `credential-lab/src/pins.ts` | M | Compares declared dependencies with remote heads. Version drift requires review. |
| `credential-lab/src/request.ts` | M | Offer versus share directions, response modes, signed request construction and correlation. |
| `credential-lab/src/respond.ts` | M | Simulated responder using wallet code or reference partial logic. |
| `credential-lab/src/response-live.ts` | M | Daemon-dependent verification and decryption adapter. |
| `credential-lab/src/response-store.ts` | M | Single-process duplicate handling and diagnostic persistence. Avoid plaintext storage. |
| `credential-lab/src/response.ts` | M | Envelope signature and time, request hash, encryption and signed credential checks. |
| `credential-lab/src/rpc.ts` | M | Testnet chain-ID check and daemon adapter. Never rely on port selection alone. |
| `credential-lab/src/server.ts` | M | Management routes, hosted data and callback boundaries. Review caller policy before reuse. |
| `credential-lab/src/templates.ts` | M | Example schema fields and mock issuer selection. |
| `credential-lab/src/types.d.ts` | M | Local type declarations for the lab. |
| `credential-lab/src/visuals.ts` | M | Placeholder credential artwork. |
| `credential-lab/src/wallet-code.ts` | M | Loads a separate wallet source checkout with stubs. No device evidence. |
| `credential-lab/tests/daemon-down.test.ts` | M | Unavailable daemon error handling. |
| `credential-lab/tests/fixtures/proof-of-personhood.hex` | M | Binary fixture represented as hex, inspected for shape and size only. |
| `credential-lab/tests/guard.test.ts` | M | Wrong-chain refusal across RPC paths. |
| `credential-lab/tests/offline.test.ts` | M | Offline credential, key, request and validation cases. |
| `credential-lab/tests/partial.test.ts` | M | Missing, extra and reordered fields, salt, root, issuer and identifier binding. |
| `credential-lab/tests/public.test.ts` | M | Hosted caller checks and callback resource paths. |
| `credential-lab/tests/response.test.ts` | M | Share response and binding checks. |
| `credential-lab/tests/server.test.ts` | M | Management route and caller boundaries. |
| `credential-lab/tests/wallet-code.test.ts` | M | Source checkout path normalization. |
| `credential-lab/tools/response-encryptor/Cargo.lock` | M | Rust dependency resolution, separate from the agent. |
| `credential-lab/tools/response-encryptor/Cargo.toml` | M | Rust helper dependencies for native encryption simulation. |
| `credential-lab/tools/response-encryptor/src/main.rs` | M | Test helper input bounds and matching-key round trip. No native wallet test performed. |
| `credential-lab/tsconfig.json` | M | Separate TypeScript build settings. |
| `decs.d.ts` | Same | Ambient TypeScript declarations. |
| `docs/UserDataRequestDetailstestmobile.md` | Same | Empty at both pins. See the notes under __tests__. |
| `docs/appencryption.md` | Same | Derivation, response and validation discussion. Reconcile with December field rename. |
| `docs/datapackettestmobile.md` | Same | Packet flags and validation proposals. Mobile restricts direction. |
| `docs/genericrequests/DataPacketRequestDetails.md` | Same | URL descriptor and recipient patterns. |
| `docs/genericrequests/loginrequest.md` | Same | Authentication example. Bind login to a fresh session. |
| `docs/genericrequests/userdatarequest.md` | Same | Request construction variants. Check encryption and binary values. |
| `docs/transaction-signing-request-feature-plan.md` | B | Proposed transaction feature and UI scope. |
| `docs/tx-signing-wif-refactor-plan.md` | B | Proposed signer changes. Never move signing material into the web layer. |
| `docs/verus-mobile-tx-signing-patch-plan.md` | B | Proposed wallet validator and handler work, outside tagged Mobile support. |
| `jest.config.js` | Both | Jest test selection and fixture exclusions. M separates lab tests. |
| `package.json` | Both | M uses pnpm workspace pins. B uses Yarn and Git sources. Consult their respective lockfiles. |
| `pnpm-lock.yaml` | M | Resolved M app and lab dependencies. Compare with the Mobile lock before relying on class identity. |
| `pnpm-workspace.yaml` | M | Workspace and shared dependency overrides for both M packages. |
| `public/app.js` | Both | Browser validation, field assembly, amount and slippage conversion. B adds service and template flows. |
| `public/examples.js` | M | Example form presets. Never use example inputs as real identities. |
| `public/lab-examples.js` | M | Credential lab scenario presets. |
| `public/lab.js` | M | Lab selection, request generation, polling and results. Public script differs from this pin. |
| `public/shell.js` | M | Switches the Requests and Credential lab views. |
| `public/steps.js` | M | Guided request stages and defaults. Public script differs from this pin. |
| `public/styles.css` | Both | QR form presentation. No protocol constraints. |
| `rules.md` | Same | Empty at both pins. |
| `scripts/update-verus-libs.mjs` | M | Automates moving dependency pins. Require compatibility review before any change. |
| `src/index.ts` | Same | Terminal identity update example. Examine explicit system and signature flags. |
| `src/keydefiner.ts` | Same | DefinedKey serialization helper. Check the intended namespace. |
| `src/routes/index.ts` | Both | Request handler exports. Only B exports service and transaction handlers. |
| `src/routes/requests/authentication.ts` | Both | Expiry and recipient constraints on the authentication ordinal. |
| `src/routes/requests/createAttestationTab.ts` | Both | Hosted descriptor, packet signing and recipient-constrained handoff. |
| `src/routes/requests/dataPacket.ts` | Both | Flag construction, URL references, hashing and packet signature handling. |
| `src/routes/requests/encryption.ts` | Both | Authentication then derivation. B requires a response address while M permits omission. |
| `src/routes/requests/invoice.ts` | Both | Integer amount, destination and flags. Verify the actual tag object separately. |
| `src/routes/requests/serviceSigner.ts` | B | Target resolution, service signature, callback and polling. Require independent response verification. |
| `src/routes/requests/txSigning.ts` | B | Custom JSON detail and optional service signature. No Mobile transaction validator. |
| `src/routes/requests/updateIdentity.ts` | Same | Shared CLI-style changes to typed identity detail. Detail request ID is separate from envelope ID. |
| `src/routes/requests/userData.ts` | Both | M creates buffers and supports envelope encryption. B uses strings and omits that target. |
| `src/routes/utils.ts` | Both | Response type mapping, signer metadata and request hash. M also propagates a response encryption address. |
| `src/server.ts` | Both | Express routing, discovery and hosted attestation data. M mounts the lab. B adds signing routes. |
| `tmp-compare/package.json` | Same | Comparison scratch manifest outside the request path. |
| `tsconfig.json` | Both | Compiler and source layout. Keep compiled output separate from reviewed sources. |
| `views/index.ejs` | Both | Top-level EJS assembly. M integrates a stepper and lab. B adds extra tabs. |
| `views/lab.ejs` | M | Issuer and verifier forms including selected-field controls. |
| `views/tabs/app-encryption/panel.ejs` | Both | Form controls for response encryption, derivation indices and key requests. |
| `views/tabs/app-encryption/reference.ejs` | Both | Explanatory UI copy for response encryption, derivation indices and key requests. |
| `views/tabs/auth/panel.ejs` | Both | Form controls for request ID, expiry and recipient constraints. |
| `views/tabs/auth/reference.ejs` | Both | Explanatory UI copy for request ID, expiry and recipient constraints. |
| `views/tabs/create-attestation/panel.ejs` | Both | Form controls for issuer data, signatures, hosted hash and recipient. |
| `views/tabs/create-attestation/reference.ejs` | Both | Explanatory UI copy for issuer data, signatures, hosted hash and recipient. |
| `views/tabs/data-packet/panel.ejs` | Both | Form controls for packet mode, signable objects and optional URL. |
| `views/tabs/data-packet/reference.ejs` | Both | Explanatory UI copy for packet mode, signable objects and optional URL. |
| `views/tabs/invoice/panel.ejs` | Both | Form controls for currency, destination, flags, tag and slippage. |
| `views/tabs/invoice/reference.ejs` | Both | Explanatory UI copy for currency, destination, flags, tag and slippage. |
| `views/tabs/service-signer/panel.ejs` | B | Form controls for service identity update and callback status. |
| `views/tabs/service-signer/reference.ejs` | B | Explanatory UI copy for service identity update and callback status. |
| `views/tabs/tx-signing/panel.ejs` | B | Form controls for custom transaction bytes, output totals and fee. |
| `views/tabs/tx-signing/reference.ejs` | B | Explanatory UI copy for custom transaction bytes, output totals and fee. |
| `views/tabs/update/panel.ejs` | Both | Form controls for identity changes, multimap and authority controls. |
| `views/tabs/update/reference.ejs` | Both | Explanatory UI copy for identity changes, multimap and authority controls. |
| `views/tabs/user-data/panel.ejs` | Both | Form controls for credential search, issuer and requested keys. |
| `views/tabs/user-data/reference.ejs` | Both | Explanatory UI copy for credential search, issuer and requested keys. |
| `yarn.lock` | B | Resolved B Git dependencies, including the RPC client commit absent from the direct dependency string. |
