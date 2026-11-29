# MemRouter: project context

Handoff notes from the planning conversation, written 29 November 2026. This file is meant to be read cold by a person or a coding agent, so it repeats what was decided and why.

## 1. What MemRouter is

"OpenRouter for agent memory." Two parts:

1. **An open-source library** that puts several agent-memory providers behind the same two calls, `add(messages)` and `search(query)`, with a `provider` setting to switch between them.
2. **A public scoreboard** that runs every provider through the same benchmark, with the same answer model, the same judge and the same retrieval budget, and publishes accuracy, latency, tokens returned and cost.

It is a side project. The goal is traction and a good public demo, not revenue.

## 2. Decisions made

| Decision | Choice | Why |
|---|---|---|
| Form | Open-source library plus hosted scoreboard | Keeps it side-project sized |
| User data | MemRouter never stores it | Avoids privacy policy, deletion duties and legal work |
| Provider switching | Replay raw messages from a local file | Translating one provider's stored memories into another's format is lossy and hard |
| Where the log lives | On the user's own machine or storage | So nothing passes through MemRouter |
| Keys | Users bring their own provider keys | No billing, no key custody |
| Production routing and failover | Not in scope | Memory is stateful, so you cannot fail over to a provider that never saw the data |
| Name | MemRouter | Fits the tagline; see the collision warning in section 8 |

### How switching works

- The library appends every original message to a local log file in one standard format.
- `memrouter migrate --to <provider>` loops through that file and calls the new provider's add operation, so the new provider builds its own memory from scratch.
- The user pays the new provider's processing cost.
- Results after a switch can differ, because each provider extracts different things from the same conversation. Say this up front.
- Deletes and edits must also be applied to the log, or they return on the next switch.

### Interface

```python
from memrouter import Memory

mem = Memory(provider="mem0")
mem.add(messages)
mem.search("Which city did I say I was moving to?")
```

```
$ memrouter migrate --to zep
```

## 3. First version scope

- Three providers (Mem0, Zep, Supermemory) plus a plain vector-search baseline.
- A 50 to 100 question subset of LongMemEval, with one answer model and one strict judge. Publish the judge prompt.
- One results page (the scoreboard) and one side-by-side playground: the same long conversation fed to every provider, then one question, with each answer, its latency and its cost.
- Open-source the test harness so providers can dispute a result with a pull request.

The demo for X/Twitter: "I told four memory systems the same story, then asked one question. Here is who remembered."

## 4. Why this niche

The "OpenRouter for X" wave followed Stripe's agreement to acquire OpenRouter (announced August 2026). OpenRouter has itself absorbed image, video, speech, transcription, web search and embeddings. About a dozen other categories were checked and none was empty. Agent memory had the weakest incumbents.

### The opening in memory

- Vendor and independent scores disagree widely. One independent leaderboard notes Mem0 reporting 94.4 on LongMemEval against 56.0 in its own runs, and Zep reporting 94.7 on LoCoMo against 63.8.
- There is no official leaderboard; benchmark authors publish datasets, not rankings.
- Setups differ between vendors (answer model, judge, number of memories retrieved; for example top 200 versus top 20).
- LoCoMo itself is flawed: an audit found errors in 6.4% of its answer key and a judge that accepted about 63% of deliberately wrong answers. This is why the plan uses LongMemEval and a strict judge.
- Ingestion cost varies a lot. One independent test measured about $0.08 to save one LoCoMo chat on Mem0, against $1.08 on Graphiti and $0.87 on Letta.

### Existing players

- **memio** (open-source Python library): swaps between Mem0, Zep, Chroma, Letta, Qdrant and Supermemory. It has no hosted scoreboard. https://pypi.org/project/memio/
- **Independent comparison articles** with static tables exist, for example https://aiagentmemory.org/articles/agent-memory-leaderboard/ and https://agentsystems.blog/agent-memory-benchmark
- No live scoreboard that anyone can re-run with their own keys was found. A web search finding nothing is not proof, and X was not searched.

## 5. Risks and things to check before building

- Each provider's terms on publishing benchmark results.
- What a full benchmark run costs in API fees, and how often it needs re-running.
- Each provider's bulk import and export support, which decides how smooth a replay is.
- Providers that score badly will call the test unfair. The defence is a fully published method.
- The scoreboard goes stale if it is not re-run when providers ship updates.
- A larger benchmarking site could add a memory category.

## 6. Ideas considered and dropped

| Idea | Why dropped |
|---|---|
| Hosted handoff file (MemRouter stores conversations) | Privacy and legal burden; replaced by the local file |
| Time-series forecasting arena | TSFM.ai already hosts the models |
| CAPTCHA solving for agents | It defeats sites' security controls, is crowded, and the industry is moving to signed agent identity (Web Bot Auth) |
| Agent-access scoreboard (which sites admit signed agents) | Suggested as the clean alternative to CAPTCHA solving; not pursued |
| AI-text detector comparison | Eden AI already does it; the topic is touchy |
| Prompt-injection guardrail comparison | A public re-runnable leaderboard and a unified library already exist |
| Quick-commerce price comparison for agents | No commerce ideas; also scraping and terms risk |
| OCR, coding harnesses, agent tools, India LLM gateway, browser agents, agent payments | All have established players |

## 7. Brand system

Saved at https://claude.ai/artifact/VP6aBQXscqQxCqrZ7BmoTW. Everything needed to rebuild it is written out below.

### Positioning

MemRouter is a referee, so it must not look like any vendor. Colours and typefaces read from neighbouring sites' live stylesheets:

| Site | Main colours | Typefaces |
|---|---|---|
| Mem0 | Lavender, purple | Inter, Geist |
| Zep | Deep purple | Reckless, Neue Montreal |
| Supermemory | Navy, blue | Newsreader, Geist |
| Letta | Charcoal, orange-red, blue | Fira Code |
| OpenRouter | Purple plus accents | Plus Jakarta Sans, Geist Mono |
| BoxRouter | Near-black, emerald | Plus Jakarta Sans |
| HarnessRouter | Off-white, coral | IBM Plex Mono, Inter, Instrument Serif |

Yellow was unclaimed.

### Colour tokens

| Token | Light | Dark | Use |
|---|---|---|---|
| `paper` | `#f4f6f5` | `#101513` | Page ground |
| `panel` | `#ffffff` | `#19211e` | Raised surfaces: tables, code, playground columns |
| `ink` | `#121815` | `#eef2ef` | All text; the wordmark |
| `ink-muted` | `#56605b` | `#a3ada8` | Secondary text: units, column heads, notes |
| `rule` | `#d5dad7` | `#2b3531` | Decorative hairlines only |
| `neutral` | `#76807b` | `#8a948f` | Every provider's bar; input and button borders |
| `signal` | `#ffd60a` | `#ffd60a` | The highlight fill, logo tile, primary button |
| `on-signal` | `#121815` | `#121815` | Text on a signal fill |
| `signal-ink` | `#7a5d00` | `#ffd60a` | Yellow as text, link, icon or focus ring |
| `miss` | `#b3261e` | `#ff9a8f` | Failed recall or error, always with the word |

All text pairs were checked at 4.5:1 or better in both themes. On a light ground `signal` is a fill only.

### Type

Archivo for words and Chivo Mono for numbers and code, both from Google Fonts.

| Style | Family | Size / line | Weight |
|---|---|---|---|
| `display` | Archivo | 64 / 60 px | 800, tracking -0.02em |
| `title` | Archivo | 32 / 36 px | 700, tracking -0.01em |
| `heading` | Archivo | 20 / 26 px | 700 |
| `body` | Archivo | 16 / 26 px | 400 |
| `caption` | Archivo | 13 / 20 px | 500 |
| `score` | Chivo Mono | 40 / 40 px | 600 |
| `data` | Chivo Mono | 14 / 22 px | 400 |

### Spacing and radius

- Spacing: 4, 8, 16, 32 px (`space-1`, `space-2`, `space-4`, `space-8`).
- Radius: 2 px for bars, cells and highlights; 6 px for panels, buttons and inputs; 999 px for status pills only.

### Rules that define the look

- **The highlight:** a `signal` bar with 2 px corners behind the leading row of a table or chart. It marks a measured result, spans the full row, and appears once per view. If scores tie within the margin of error, highlight none.
- Every provider is drawn in `neutral`. No provider gets its own or its brand colour.
- No gradients, shadows or tints of `signal`.
- Every measured number is set in the mono family; numeric columns are right-aligned.
- Charts start at zero and print the run date, question count and judge beneath.
- Focus is a 2 px solid `signal-ink` outline with a 2 px offset.

### Voice

- State the number, then the conditions.
- Plain verbs and sentence case everywhere. Buttons say what they do: "Run the test", "Copy the command".
- "We" for MemRouter, "you" for the developer, "providers" for the companies.
- No superlatives about any provider, no emoji, no exclamation marks.
- Errors say what failed and what to do.

### Logo

A lowercase "m" drawn as a bus bar (one rail feeding three drops) on a `signal` tile. The wordmark is lowercase "memrouter" in Archivo ExtraBold at 112% width, converted to outlines. In running text the name is written MemRouter.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="6" fill="#ffd60a"/>
  <path d="M12 18H52V46H43V30.25a3.25 3.25 0 0 0-6.5 0V46H27.5V30.25a3.25 3.25 0 0 0-6.5 0V46H12Z" fill="#121815"/>
</svg>
```

## 8. Name collision warning

"MemRouter" is also the title of a May 2026 research paper, "MemRouter: Memory-as-Embedding Routing for Long-Term Conversational Agents" (https://arxiv.org/abs/2605.00356), with a public code repository of that name. It is a research method, not a product, but it is in the same field.

Availability checked on 29 November 2026:

| Place | Status |
|---|---|
| PyPI `memrouter` and `mem-router` | Free |
| npm `memrouter` | Free |
| GitHub org `memrouter` | Taken: an organisation with zero public repos, created 22 January 2026 |
| memrouter.com | Registered 29 September 2025 via Namecheap, parked |
| memrouter.ai, memrouter.io | Free |
| memrouter.dev | Unclear, check at a registrar |
| X handle | Not checked |

The code lives at https://github.com/ShivankK26/MemRouter.

## 9. Landing page

Designed on a canvas at https://claude.ai/artifact/5Tte4DEW863dNEv9vqHzkD. It was not rendered and checked. Structure and copy:

1. **Navigation:** logo; Scoreboard, Method, Library, Limits; "View on GitHub".
2. **Hero:** "One API for agent memory. One scoreboard nobody owns." Subline: "MemRouter is an open-source library that puts memory providers behind the same two calls, and a public scoreboard that tests them all the same way." Primary button "Read the scoreboard"; install command with "Copy the command". Beside it, a sample scoreboard titled "Recall accuracy" with the highlight on row 1.
3. **Method:** "Same test. Same judge. Your keys." Three points: the same conversations, the same judge, your own keys.
4. **Library:** "Two calls, any provider", then "Switch without starting over", with the code sample and the migrate command.
5. **Playground:** "Ask every memory the same question", with one column per provider showing a pass or miss pill, the answer, latency and cost.
6. **Limits:** "What the scoreboard can't tell you": how a provider does on your data; who wins a close race; what happens next month; anything beyond recall.
7. **Closing:** "Run it on your own history", with "View on GitHub" and "Read the scoreboard".
8. **Footer:** "MemRouter is open source and not affiliated with any memory provider."

Layout: 1200 px maximum content width, 32 px side padding, 96 px section padding, sections alternating `paper` and `panel`, a dark `ink` band for the closing section. Columns wrap at phone width.

### Placeholders to replace

- `Provider A` to `Provider C`, `[score]`, `[ms]`, `[cost]`, `[N]`: fill only with real results from real runs. Do not publish invented numbers next to real vendor names.
- GitHub links need the repository address above.

## 10. Next steps

1. ~~Check the name.~~ Done, see section 8. Decide whether the paper and org collisions matter.
2. Read each provider's terms on benchmarking and their import and export APIs.
3. ~~Write the four adapters and the local log format.~~ Skeleton in `memrouter/`. Adapters are untested against live APIs.
4. Build the harness on a LongMemEval subset and estimate the cost of one full run.
5. Build the scoreboard page and playground from the brand tokens.
6. Run once, replace the placeholders, and launch with the side-by-side demo.

## 11. Background: how the conversation got here

It started from https://boxrouter.ai/, which puts sandbox providers (isolated machines where AI agents run code) behind one API, picks the cheapest or fastest, and fails over between them. That led to the question of which "OpenRouter for X" idea was still open. The pattern works when there are many near-interchangeable providers, price or quality varies by job, integrating each one is tedious, and usage is metered. Its weak points are thin margins, dependence on the providers, and big players adding routing themselves.
