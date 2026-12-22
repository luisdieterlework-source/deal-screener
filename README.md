# Deal Screener

**An AI agent that assesses and sorts investment opportunities, built for family offices looking at the DACH Mittelstand.** Two jobs:

1. **Deal-flow triage.** Upload a week's inbound opportunities (teasers, IMs, decks, fund
   factsheets), get a ranked list in minutes: which few deserve a deeper look
   and **why**, and a one-line reason for every rejection, so you can reply to the sender quickly.
   Each opportunity is judged on its own merits, from a family office or private equity point of view.
   Paste your own criteria: the tool shows which ones a deal meets, but they never change the verdict.
   Returns are computed in code, not by the language model: ticket, entry multiple, 5-year IRR and
   a **price limit**, the highest entry multiple at which the deal still returns 12 % a year without debt.
   A price above that limit is a negotiation point, not an automatic rejection.
2. **Screening memo.** Paste a company website (optionally upload the annual accounts) and get a
   sourced, max. 2-page German memo for an investment committee: verdict with scores, key facts,
   ownership and succession, competitors, red flags (only with a source), an **IC simulation**
   (three investor personas that argue only from the memo's facts) and questions for management.

The triage is a first assessment, not an investment decision. Anything the agent cannot find is
marked *Unknown*; numbers the code cannot find in the document are flagged.

![Deal-flow triage: 16 fictional opportunities, ranked](docs/triage.png)
<sub>Deal-flow triage on 16 fictional opportunities (example in the app sidebar, no API key needed).</sub>

**Example output:**
- Triage: [16 fictional opportunities](examples/triage/beispiel.json).
- Memo: [Wanzl](examples/wanzl.md) ([PDF](examples/wanzl.pdf)), produced by a real run.
- Return method in plain language: [docs/METHODIK.md](docs/METHODIK.md). Product goals and quality bar:
  [docs/ZIELBILD.md](docs/ZIELBILD.md) (both German).

---

## Quick start (3 commands)

```bash
pip install -e ".[ui]"
```

```bash
export ANTHROPIC_API_KEY=sk-ant-...      # or: cp .env.example .env and edit it
```

```bash
streamlit run app.py                      # or: python -m deal_screener https://www.wanzl.com
```

The CLI writes `memos/<company>.md`, `.json` and `.pdf` and streams progress to stderr (abridged):

```text
▶ Screening https://www.wanzl.com with claude-opus-5-5
🔎 Searching: Wanzl Umsatz Jahresabschluss 2024
📄 Reading: https://www.wanzl.com/de_DE/unternehmen
...
✔ Done: 30 tool calls, ~64,000 tokens
memos/wanzl-gmbh-co-kgaa-wanzl-gruppe.md
```

Re-render an existing memo without an API call: `python -m deal_screener --render examples/wanzl.json`.

Add documents (annual accounts, teaser, IM) to ground the key figures:
`python -m deal_screener https://www.firma.de --doc jahresabschluss-2024.pdf --doc teaser.pdf`.
In the web app, use the upload field above the Screen button (PDF, Word, PowerPoint, Excel, TXT, MD, CSV, e-mail as .eml, or a ZIP with all of them). Figures from uploaded annual
accounts take precedence over press numbers; documents are cited as `D1, S. 4`. Document
sources that point to a file that was not uploaded are removed by code.

### Deal-flow triage

In the app, a run can be **paused** (running opportunities finish, no new ones start) or **stopped** (finished results are
kept). An optional hints field (CLI: `--hints`) says what to look at; the tool answers each hint per opportunity.
Hints never change the yardstick: wishes about region, size or a certain verdict are ignored for verdict and score.

Screen many opportunities (one document each: teaser, IM, deck, fund factsheet)
and get a ranked list, in the app tab "Deal-Flow-Triage" or via:

```bash
python -m deal_screener triage teaser/*.pdf --role fo --criteria testdata/triage/KRITERIEN.md --out triage/
```

- **Stand-alone judgement.** The verdict depends on quality, price, risk and data only. Country, revenue
  and ticket are extracted as facts to filter by in the app and in Excel.
- **Roles set the point of view:** `fo` (family office: capital preservation, 12 % a year without debt) and `pe`
  (private equity: exit, 20 % with 3.5x debt). Both returns are always shown.
- **Buyer box.** Paste a website text, an e-mail or notes; the tool orders it into criteria you can edit. Entries without
  a quote in your text are not taken over, missing fields are named. CLI: `python -m deal_screener buyer-box profile.txt`.
- **Your criteria are compared last.** The model first sees them after the verdict is fixed, so they cannot
  influence it. Output: "5 of 6 met; not met: region".
- **Two steps per document:** the model extracts the inputs (EV, EBITDA history and plan, stake,
  net debt, capex), the code computes the returns (`deal_screener/returns.py`), the model judges
  with those numbers. The exit multiple equals the entry multiple, capped at 8x EBITDA.
- **Second checker.** An independent run without web access compares every reason, pro, contra and warning with the
  document. Inexact claims get a correction, refuted ones an objection; nothing is deleted. Code looks up its
  quotes. It caught 24 of 24 planted errors in every run and wrongly corrected 0 to 4 of 24 true claims. Skip it with `--no-second-check`.
- **The verdict follows from the score card** by a fixed rule, so equal scores always get equal verdicts.
- **Ranking in code, within comparable types** (companies, startups, funds, other): verdict, then score.
- **Output:** cards and a rejection table in the app, plus Markdown, Excel and a PDF overview (one to two pages).

**Test set.** `testdata/triage/` holds 16 fictional teasers (direct deals, a carve-out, seed rounds,
a token sale, real estate, funds) with rough expectations fixed before the first run and hidden problems
(customer concentration, adjusted vs. reported EBITDA, hockey-stick plan, standalone costs). Check a run with
`python testdata/triage/evaluate.py triage/triage.json --role fo`. Results of that run (Sonnet, up to
$1.35 per 16 documents and role): all clear cases as expected (13/13 family office, 9/9 private equity), all
hidden problems found, 16/16 clearly missed criteria recognised. Log: [testdata/triage/ERGEBNISSE.md](testdata/triage/ERGEBNISSE.md). The expectations come from
the tool's author, so this is a sanity check, not independent proof (see Limitations).

## Architecture

```mermaid
flowchart LR
    U[User: URL + optional name] --> UI[Streamlit app.py / CLI]
    UI --> A[agent.screen]
    subgraph SDK[Claude Agent SDK session]
        M[Claude model] -- tool call --> H{PreToolUse hook<br/>Budget guard}
        H -- allowed --> WS[WebSearch<br/>built-in]
        H -- allowed --> FP[fetch_page<br/>in-process MCP tool]
        H -- denied: budget spent --> M
        WS --> M
        FP --> M
    end
    A --> SDK
    FP -->|HTTP GET, SSRF guard,<br/>HTML to text, 12k char cap| WEB[(Public web)]
    M -- final JSON --> P[parsing: extract + validate<br/>pydantic schema]
    P -- invalid --> R[one repair turn] --> M
    P --> C[citation audit:<br/>drop dangling ids,<br/>flag uncited claims]
    C --> MD[render_md] --> UI
    C --> PDF[render_pdf] --> UI
```

### How the agent loop works

1. **Setup.** `agent.screen()` builds a `ClaudeSDKClient` with a system prompt (research plan +
   evidence rules + JSON schema), two tools only (`WebSearch` and our `fetch_page`), no local
   settings, no file or shell access.
2. **Research.** Claude decides what to search and read: company site first, then funding,
   recent news (including negative news), competitors. Each tool call streams to the UI as a
   progress line.
3. **Guardrails.** Every tool call passes a `PreToolUse` hook backed by a `Budget` object.
   - *Tool calls* (soft limit): once `DEAL_SCREENER_MAX_TOOL_CALLS` is reached, further calls are
     denied with the message "budget exhausted, write the memo now with what you have". The agent
     finishes gracefully instead of crashing.
   - *Tokens* (hard limit): usage is summed per API response. At 80% of `DEAL_SCREENER_MAX_TOKENS`
     tools are denied; above 100% the run is interrupted with a clear error.
   - *Cost* (optional): `DEAL_SCREENER_MAX_BUDGET_USD` is passed to the SDK as a hard ceiling.
   - *Cost per day* (web app, always on): `spend.py` adds up what all visitors spent today and starts nothing new once
     `DEAL_SCREENER_DAILY_LIMIT_USD` has no room for another run. A triage in progress keeps its finished results.
   - `max_turns` is set as a backstop.
4. **Structured output.** The final reply is one JSON object. `parsing.py` extracts it (fenced or
   bare), validates it against a pydantic schema and, if it fails, asks the agent once to repair it.
5. **Citation audit.** Citations pointing at non-existent sources are removed, unused sources are
   dropped and the rest renumbered. Factual claims with no source are tagged *(unbelegt)*. A red flag
   marked "found" without a source is deleted. "Unbekannt" is an accepted answer.
6. **Rendering.** The same `Memo` object is rendered to Markdown (UI, GitHub) and PDF (reportlab).

## Configuration

All settings come from environment variables (or `.env`, or Streamlit secrets). The API key is
never read from anywhere else and never logged; `Settings.__repr__` hides it.

| Variable | Default | Meaning |
|---|---|---|
| `ANTHROPIC_API_KEY` | (required) | Anthropic API key. A missing key fails fast with a clear message. |
| `DEAL_SCREENER_MODEL` | `claude-opus-5-5` | Any Claude model id (command line only). |
| `DEAL_SCREENER_MAX_TOOL_CALLS` | `30` | Searches plus page reads per run. |
| `DEAL_SCREENER_MAX_TOKENS` | `400000` | Input + cache-write + output tokens per run (cache reads excluded). |
| `DEAL_SCREENER_MAX_BUDGET_USD` | empty | Optional hard cost ceiling per run. |
| `DEAL_SCREENER_DAILY_LIMIT_USD` | `10` | Web app only: limit per day (German time) for all visitors together, about 50 opportunities. |
| `DEAL_SCREENER_ACCESS_CODE` | empty | If set, the app asks for this code before any paid run. Examples stay free. |

## Deploy to Streamlit Community Cloud

1. Push this repo to GitHub (public or private).
2. On [share.streamlit.io](https://share.streamlit.io), choose **Create app**, select the repo and
   branch, and set the main file to `app.py`. Dependencies come from `requirements.txt`.
3. Under **Advanced settings → Secrets**, paste:
   ```toml
   ANTHROPIC_API_KEY = "sk-ant-..."
   DEAL_SCREENER_MAX_BUDGET_USD = "2"
   DEAL_SCREENER_DAILY_LIMIT_USD = "10"
   DEAL_SCREENER_ACCESS_CODE = "choose-a-code"
   ```
4. Deploy. The example memos in the sidebar work without a key, so visitors can see output
   before anyone pays for a run.

> A public deployment spends your API credits for every visitor's run. Set
> `DEAL_SCREENER_ACCESS_CODE` and `DEAL_SCREENER_MAX_BUDGET_USD` before sharing the link. The daily
> limit is on by default, but its counter is a file on the server: a restart or a new deploy sets it back to zero. Set a spend
> limit in the Anthropic Console as the final safety net.

## Project structure

```text
deal_screener/
  agent.py        agent loop: SDK options, streaming, budget hook, repair turn
  prompts.py      system prompt + JSON schema (single source of truth)
  tools.py        fetch_page tool: URL checks, SSRF guard, HTML to text
  guardrails.py   Budget: tool-call and token limits
  spend.py        daily cost limit of the web app
  models.py       pydantic memo schema
  parsing.py      JSON extraction, validation, citation audit
  render_md.py    Markdown renderer
  render_pdf.py   PDF renderer (reportlab)
  config.py       env-based settings, clear missing-key error
  uploads.py      ZIP archives to documents, unique names
  job.py          background run for the app: pause and stop
  documents.py    PDF, Word, PowerPoint, Excel and text readers, header cleanup, size caps
  triage.py       triage: prompts, two-step run per document, number check, ranking
  returns.py      return calculator: ticket, multiples, IRR, price limit (see docs/METHODIK.md)
  roles.py        roles: point of view, return yardstick, example criteria
  buyer_box.py    raw investor text to criteria, every entry needs a quote
  verify.py       second checker: independent run, quote lookup in code
  triage_render.py  triage as Markdown, Excel and PDF
  cli.py          python -m deal_screener (memo) and python -m deal_screener triage
app.py            Streamlit UI (memo and triage tabs)
examples/         sample memo (Wanzl) and sample triage
testdata/triage/  fictional teasers, expectations, evaluator, results log
tests/            pytest suite, agent mocked; no network or key needed
```

## Tests

```bash
pip install -e ".[dev]" && pytest -q
```

156 tests cover JSON extraction, schema validation, the citation audit, Markdown and PDF
rendering, budget limits, settings, HTML parsing, the SSRF guard, document readers, the return
calculator (cap, price limit, net debt edge cases), the triage flow, the CLI, the Streamlit app
(example triage, access code), and the full agent loop against a fake SDK client (happy path,
denied tool calls, repair turn, token-limit interrupt, API errors). CI runs them on Python 3.11
and 3.13.

## Design decisions

- **Claude Agent SDK, not a hand-rolled loop.** The SDK provides the tool loop, the built-in
  WebSearch tool, hooks and cost tracking. Our code covers what is domain-specific: what to
  research, how to check it, how to present it.
- **Our own `fetch_page` instead of the built-in WebFetch.** WebFetch returns a model-written
  summary of the page. `fetch_page` returns the page's actual text, so the agent cites what the
  page says. It also lets us enforce timeouts, a 2 MB download cap, a 12k character cap (which
  protects the token budget), and an SSRF guard that blocks localhost and private IPs (relevant
  for a hosted app).
- **JSON first, then deterministic rendering.** The model fills in a schema; Python renders it.
  This keeps the memo format identical across runs, makes citations checkable in code, allows
  Markdown and PDF from one object, and makes the formatting testable without an API.
- **Make uncertainty visible.** A screening memo with an invented number is worse than one with
  "Unknown". The prompt asks for Unknown, the audit flags uncited claims, and the disclaimer is
  part of every memo.
- **Soft tool limit, hard token limit.** Cutting a run off at tool call N would waste the
  research done so far. Denying further tools makes the agent write the memo with what it has.
  Tokens are the real cost driver, so they get the hard stop.
- **Cache reads are excluded from the token count.** Each turn re-reads the cached conversation.
  Counting those reads would hit the limit after a few turns without reflecting real cost (cache
  reads are billed at about a tenth of the input price). The optional USD ceiling covers total cost.
- **One model, no choice in the app: `claude-opus-5-5`.** Sonnet and Fable were tested on the same files. Users should
  not have to pick a model. `DEAL_SCREENER_MODEL` changes it for the command line only.
- **No database, login or queue.** One run produces one memo. Files and downloads are enough for
  this scope.
- **No python-dotenv.** A 15-line `.env` loader avoids a dependency, and it never overrides real
  environment variables.

## Limitations

- **Public information only.** Private-company financials are mostly estimates (Sacra, press
  leaks). The memo labels them as estimates but cannot verify them.
- **Pages that need JavaScript, logins or paywalls** come back thin. The agent then relies on
  search snippets.
- **The citation audit checks structure, not meaning.** It verifies that a claim cites a real
  source. It does not verify that the source supports the claim; that still needs a human
  spot-check.
- **Two-page target.** The prompt sets hard word limits and the agent warns if the PDF exceeds two
  pages; very source-heavy cases can still run over.
- **Private financials.** EBITDA and debt of family-owned companies are rarely public; the
  Bundesanzeiger blocks automated access (captcha), which we do not bypass. Upload the annual
  accounts instead (scanned PDFs without a text layer are skipped; no OCR yet).
- **Uploaded documents go to the Anthropic API.** The app stores nothing, but documents under an NDA
  belong in your own deployment, not the public demo.
- **The triage test set is fictional and written by the tool's author.** Planned independent
  checks: re-screen past deals with known outcomes, blind rating by an M&A practitioner.
- **The second checker is the same model** and can share a blind spot; about a third of its objections were
  nitpicks in a hand check (4 of 11, out of 248 claims).
- **Without a mandate fewer deals drop out** (5 of 16 in the test set). The ranking has to do the work.
- **Return calculator is a first-pass model.** No working capital, selling costs or management
  equity; the 8x exit cap and the 12 % / 20 % yardsticks are assumptions of the tool, not market data.
  Base-case growth from short histories can be generous. Use it to compare, not to decide.
- **Each Streamlit run blocks its session** for a few minutes. That is fine for a single user, but
  there is no job queue.

## Roadmap

- [x] Upload teaser, information memorandum or annual accounts (PDF) and cross-check them with web research.
- [x] "Searched, nothing found" is only kept when the research log shows a matching search.
- [x] Deal-flow triage: screen 10–30 opportunities at once and return a ranked list.
- [x] Return calculator in code with exit cap and price limit, without and with acquisition debt.
- [ ] Independent tests: past deals with known outcome, blind rating, public listings.
- [x] Second checker: compare every claim with the document, correct or dispute what is not supported.
- [x] Buyer box: raw investor text to an ordered, editable list of criteria.
- [x] Stress test with 40 messy files.
- [x] Look-back test with 15 real bond prospectuses of known outcome (`testdata/rueckblick/`): the score separates later
      failures from survivors (0.78 to 0.88, guessing = 0.5), but not better than the bond's coupon alone.
- [ ] Deeper sources: Crunchbase or PitchBook APIs, SEC EDGAR, Companies House, job postings for
      headcount trends.
- [ ] Memo diffing: re-screen a company monthly and highlight what changed.
- [x] Daily cost limit for the hosted app.
- [ ] Export to Notion or Google Docs.

## License

[MIT](LICENSE). Example memos use public information only and are not investment advice.
