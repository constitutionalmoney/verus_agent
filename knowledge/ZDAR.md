# Zdar as a Testnet DREAM reference

Reviewed 2026-12-22. The [public site](https://zdar-7a4fc.web.app/) exposes
a browser proof of concept. The [project link](https://github.com/michaeltout/zdar)
and [README link](https://github.com/michaeltout/Zdar/tree/main?tab=readme-ov-file)
resolve to the same [source snapshot](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/README.md)
under the [MIT license](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/LICENSE). The landing page and
[startup script](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/public/startup.js) were inspected statically.
No wallet connection, claim, message, relay, payment or chain interaction
was exercised. The release announcement's delivery speeds are anecdotal.
See [DREAM](DREAM_APPS.md) and [Mobile](MOBILE_V1.1.1-1.md) first.

## Where the state lives

Zdar can run group chat without a central chat database. It still relies on
delivery, identity and network infrastructure. Separate those dependencies
when reusing the design.

| Component | Responsibility and exposure |
|---|---|
| [Browser store](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/browser/store.cjs) | Encrypted IndexedDB holds device signing material, grants, Messaging Layer Security (MLS) state, local history and pending writes. A non-exportable Web Crypto key protects the snapshot. Same-origin code can use it, so site updates and scripts are in the trust boundary. Clearing site data can lose the device. |
| [Chat records](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/chat-records.cjs) and [MLS client](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/mls-runtime/client.mjs) | The browser authenticates and encrypts messages with MLS, then wraps them in Sapling-encrypted descriptors. Membership and transcript records also use encrypted descriptors. The wallet's private grant is distinct from app data written via shared storage. |
| [Chain adapter](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/chain.cjs) | The browser signs storage writes locally and uses a public VRSCTEST gateway for reads and broadcast. The gateway observes queries, IP and timing. Identity revisions, fees, transaction sizes, storage IDs and ciphertext can be public. The site host observes page visits. Never promise unlinkability. |
| [Browser return handling](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/browser/response-relay.cjs) and [relay](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/relay/index.cjs) | A mailbox transports signed wallet responses with encrypted details. It can see the signer, app, network, request hash and timing. Keep the gift and reply decryptor off the relay. Acknowledge only after saving the verified result. The project describes removal on acknowledgement, a 26-hour serving cutoff and a separate two-day abandoned-object lifecycle. |
| [Issuer design](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/README.md#L48-L54) | A separate service holds unissued gifts and assignments keyed by hashed claim tokens. It observes IP and timing. Retry the same role with the same protected token to recover its assignment. This introduces issuer trust and finite inventory. It needs no chat keys or plaintext. |

## Trace a connection through the source

1. [Wallet setup](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/wallet.cjs#L124-L164) separates the app's namespace
   from the browser delegate and the user's chosen ID. On a new signup the
   issuer can supply a personal ID and a storage ID. The browser first
   arranges their common gift control and Mobile takes both into the wallet
   during approval. With an existing ID a first connection can offer storage
   alone. Returning users can connect without a gift. Check the actual
   returned user and storage set. An existing connection can leave a gift
   unclaimed. Never reuse a displayed claim as a public onboarding link.
2. [Request preparation](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/wallet.cjs#L416-L465) binds a browser chat
   public key and nonce to the signed request ID, creates a fresh reply
   recipient and protects pending state. Display one QR on desktop or open
   Mobile on the same device. Handle POST, redirect or manual return. Clear
   callback URLs promptly and keep response data out of logs and analytics.
3. [Response verification](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/wallet.cjs#L206-L253) distinguishes failed,
   refused and successful grants, matches a separate VRSCTEST storage ID
   and validates the channel. Check live control before using cached state.
   A returning approved browser can sign in without a new transaction.
   A fresh browser needs its own connection. Plan for setup, revocation
   and confirmed funding for storage fees.
4. [Conversation logic](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/chat.cjs) and [credentials](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/credential.cjs)
   treat an invitation fragment as a route to request admission. The
   creator verifies the signed identity and device binding and explicitly
   accepts or declines the person. Verify the creator too. Legacy approvals
   without a key binding require separate contact-code verification or a
   fresh sign-in. A person already admitted can bring another authorized
   browser into a conversation without a new vote.
5. Queue outgoing records durably. Zdar groups messages within a second.
   A node accepting a write can show a pending message within seconds.
   Mempool loss can remove it. Reconcile by transaction and confirm membership
   changes before relying on them. Distinguish current control from historical
   records. Avoid concurrent writes against a stale identity output.

## Device loss and payment boundaries

- The [device model](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/README.md#L22-L34) allows four browsers per
  identity per conversation. A fifth replaces the earliest join. Another
  browser normally lacks the earlier transcript. An optional encrypted
  history backup uses a separate private recovery code.
- For a lost device, remove app access to the storage ID in Mobile and
  reapprove retained browsers. Then use **Conversation details → Sign out
  my other browsers** for each conversation. With a surviving storage key
  an old device could otherwise rejoin. Revocation cannot erase prior copies.
- [Embedded items](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/items.cjs) include unsigned Testnet invoices
  payable to the requester, with a 1,440-block lifetime. Everyone in the
  chat can see the card even if a member is named. Verify the destination,
  amount and payment independently. A copied wallet gift can be claimed by
  the first holder. Treat every participant and transcript backup as able
  to see it. The default visible, open conversation polls status every
  30 seconds until terminal. Neither item implements exchange execution.

For another app, first adapt [browser flow tests](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/test/browser-flow.cjs)
and [issuer flow tests](https://github.com/michaeltout/Zdar/blob/1059110eff72e14c9bcf40f522976ea2be8aa73b4262ac519073b47d31718114/test/browser-issuer-flow.cjs) as design references
for synthetic fixtures. Cover declined setup, missing inventory, expired
mail, duplicate callbacks, out-of-order messages, lost devices and stale
permissions. These are upstream examples. This agent does not perform them
or inherit the browser's signing rights.
