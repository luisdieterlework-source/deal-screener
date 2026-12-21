# Example memos

| Company | Memo | PDF | Raw JSON |
|---|---|---|---|
| Wanzl (Leipheim, shopping carts and store systems, family-owned) | [wanzl.md](wanzl.md) | [wanzl.pdf](wanzl.pdf) | [wanzl.json](wanzl.json) |

## How this was produced

- **A real run of the agent** (`python -m deal_screener https://www.wanzl.com --name Wanzl`) on
  2026-12-21: 27 research steps, ~37k tokens. Memos are written in German because the tool
  targets family offices in the DACH region.
- **The run had restricted network access.** Many third-party sites could not be opened, so some
  claims rest on search-result snippets instead of full articles. A deployed instance with open
  network access reads more pages.
- **Spot-check before relying on it.** The key financials (EBITDA, debt) are marked "unbekannt"
  because they are not public. The next step is uploading the annual accounts (see
  [docs/ZIELBILD.md](../docs/ZIELBILD.md)).

## Archive

[`archive_v1/`](archive_v1/) holds the first-generation memos (Stripe, Notion, Perplexity) in the
original English VC format. They were researched during development without a live run and are kept
for reference only.

Not investment advice. Only public information was used.
