---
name: guest-board
description: Seat a review board of real Growth Podcast guests on your product doc, each seat bound to what that guest actually said in the transcripts, producing per-seat verdicts with timestamped quotes, a chair synthesis that surfaces where the guests disagree about your doc, the top fixes, and a quote check that proves every citation against the transcript. Use when the user says "guest board", "run my PRD past the podcast guests", "what would practitioners say about this doc", or wants a cited multi-perspective review of a PRD, strategy, pricing or launch plan. Do NOT use for a single cited answer to a question (use the transcript repo's /ask-the-pod) or for marketing copy against buyer personas (use /creative-agency).
compatibility: Claude Code or Cowork with Python 3 and a local clone of github.com/aakashg/growth-podcast-transcripts. Uses subagents for seats when the Agent tool exists; runs seats in sequence otherwise.
license: MIT (skill). Transcripts are Aakash Gupta's, under that repo's LICENSE.
---

# Guest Board

Put your document in front of a board of practitioners from The Growth Podcast with Aakash Gupta, and get back what each of them has said that bears on it, where they would push back, and where they disagree with each other. Exists because "review this like an expert" gets you the model's taste in a borrowed voice, and a doc review is only worth acting on when you can check who said it and when. Done means: 4 to 6 seat reviews, one chair synthesis with at least one named disagreement, a fix list, and a quote check where every citation passes.

Three hard rules:

1. **Evidence-bound, third person.** A seat reports what the guest said and applies it to the doc. It never speaks as the guest, never writes "I", and never fills a gap with what the guest "would probably think". No transcript evidence on a section means the seat writes "No evidence" for that section. The transcripts license forbids chatbots that claim to be a guest; an agent that answers *from* what they said, with citations, is the allowed shape.
2. **No unverified quote ships.** Every quote runs through `scripts/board.py verify`. A failing quote gets fixed against the transcript or cut. Paraphrase is allowed only when labeled as paraphrase and still cited.
3. **No endorsement.** Nothing in the output implies a guest reviewed, endorsed or advised on the user's product. The report carries the credit line from `templates/board-report.md`.

## Read first

| Source | Path | What to extract |
|---|---|---|
| The document | user-supplied path or paste | Sections, decisions, claims, metrics, and what the doc asks the reader to approve |
| Transcript repo | `$GROWTH_POD_REPO` or `./growth-podcast-transcripts` | Run `board.py rank` to confirm it loads; clone it if missing (command below) |
| Seat brief | `templates/seat-brief.md` | The exact brief each seat gets, including its output contract |
| Report format | `templates/board-report.md` | Report structure, citation format, credit line |
| Prior boards | `outputs/guest-board/` | Earlier runs on the same doc; re-seat the same guests so the delta is comparable |

Setup, once: `git clone --depth 1 https://github.com/aakashg/growth-podcast-transcripts` and `export GROWTH_POD_REPO=<that path>`. Never copy transcript files into the user's repo or into the report; link to them.

## Modes

```
/guest-board [doc]                       full run, board chosen from the evidence
/guest-board seats:"A, B, C" [doc]       full run with a fixed board
/guest-board rank [topics]               show who has evidence on these topics, run nothing
/guest-board verify [report.md]          quote check only
```

## The process

### 1. Extract the decision topics

Read the doc and list 5 to 8 topics where the doc makes a call a practitioner could disagree with: the eval plan, the pricing model, the success metric, the rollout, the build-vs-buy call. Give each topic 2 to 4 synonyms the way guests would say it out loud, and map each to the doc section it lives in. Topics the doc skips entirely count too ("no eval section" is a topic). Write them as one `--topics` string: `evals|eval set|golden set; pricing|price|usage-based; ...`.

### 2. Rank and seat the board

```
python3 scripts/board.py rank --topics "<topics>" --top 15
```

The output gives breadth (guests with evidence across many topics) and specialists (most evidence per topic). Seat 4 to 6:

- 2 or 3 breadth seats from the top of the ranking.
- 1 or 2 specialists for the doc's riskiest topic.
- At least one seat likely to disagree with the doc's main bet. Read a few of their turns before seating them; a board that agrees with everything was chosen badly.

Skip speakers whose name is a placeholder, and anyone with fewer than 3 matching turns. Show the user the board with one line per seat (why this guest, which topics) and proceed unless they swap someone.

### 3. Gather evidence per seat

```
python3 scripts/board.py evidence --guest "<Name>" --topics "<topics>" --max 15
```

Read the excerpts. Open the full turn in the episode file when an excerpt cuts off mid-thought; a quote pulled out of its turn's context is the commonest way to misrepresent a guest.

Speaker labels come from the transcript, not the audio, and some are wrong. A turn marked `SUSPECT LABEL` names its own speaker in the third person or reads like an ad. Read the turns around it; if the host's questions or sponsor reads carry the guest's name, drop that episode for the seat. `verify` checks the label, so it can't catch a mislabeled turn. Only reading it does.

### 4. Run the seats

One seat per guest, using `templates/seat-brief.md` with the doc, that guest's evidence, and the topic map filled in. With the Agent tool, run the seats as parallel subagents, each given only its own guest's evidence; seats that can read each other converge. Without it, run them in sequence and do not carry one seat's verdict into the next.

### 5. Chair synthesis

Write as the chair, in your own voice, not any guest's:

- **Where the board agrees**: findings two or more seats support, with their citations.
- **Where the board splits**: at least one real disagreement between seats about this doc, each side cited. If the seats agree on everything, re-read the evidence of the dissent seat before accepting it; the disagreement is usually in the transcripts and missing from the reviews.
- **Fix list**: the top 3 to 5 changes, ordered by what would change the doc's decision, each tied to the doc section and the seat(s) behind it.
- **Uncovered**: doc sections no seat had evidence on. That is a finding, not a gap to fill with opinion.

### 6. Verify and publish

```
python3 scripts/board.py verify <report.md>
```

Fix or cut every non-PASS line, then rerun until it exits 0. `WRONG_SPEAKER` usually means the quote came from the host's question; `WRONG_TIME` means the timestamp drifted to a neighbouring turn. Save to `outputs/guest-board/<doc-slug>-<date>.md` and paste the verify summary at the bottom.

## Worked example (fictional)

Coppermine Systems, a fictional device-management company, runs its "Fleet Copilot" PRD through the board (`examples/guest-board/` in the toolkit repo). Topics: evals, pricing, human approval, prototyping, trust, success metric. The ranking seats Hamel Husain and Ankur Goyal (eval specialists), Sachin Rekhi (prototyping specialist), Mahesh Yadav (breadth) and Zach Lloyd (pricing, seated as the dissent).

Excerpt of the synthesis:

> **Split: is a pure per-query meter right?** Ankur Goyal's evidence backs usage-only pricing. Zach Lloyd's says a pure meter makes users ration the product, and that Warp chose a subscription plus overages. The PRD prices to cover model cost while targeting 40% weekly use; a meter works against that target.
> **Split: eval system first, or prototype first?** All five reject going from spec to build. The eval seats put the harness first; the prototyping seats put admins first. Both fit in one discovery phase, since prototype sessions produce the traces the eval set lacks.
> **Fix 1 (§8 Plan):** a 3-week discovery phase before Q1 that produces a tested prototype and a working eval loop.

The full report has 62 quotes, all verified.

## Don't rationalize

| If you're thinking | Do this instead |
|---|---|
| "I know what this guest thinks about pricing" | You know what the model thinks. Only the evidence output counts; no turn, no claim. |
| "The quote is close enough" | Run verify. Close-enough quotes are how a guest ends up saying something they never said. |
| "Writing in the guest's voice reads better" | It breaks the license and the trust. Third person, with the date and timestamp. |
| "All seats agree, so skip the split section" | Re-read the dissent seat's evidence. Unanimous boards usually mean generic reviews. |
| "This section has no evidence, so I'll add general best practice" | Write "No evidence" and list it under Uncovered. The user can run another board on it. |
| "The host said it well" | The host is not a seat. Quotes from Aakash's questions fail as `WRONG_SPEAKER`. |
| "verify passed, so the guest said it" | verify proves the words sit under that label. A `PASS*` or `SUSPECT LABEL` turn needs a read of the turns around it. |

## Exit checklist

Before presenting the report, verify:

- [ ] 4 to 6 seats, each with a one-line reason and at least 3 matching turns
- [ ] Every seat written in third person; no "I" from a guest, no imagined positions
- [ ] Every section a seat could not support says "No evidence"
- [ ] Synthesis names at least one disagreement between seats, both sides cited
- [ ] Fix list tied to doc sections and to the seats behind each fix
- [ ] `board.py verify` exits 0 on the final report; summary pasted at the bottom; every `PASS*` line checked by reading the turn
- [ ] Credit line from `templates/board-report.md` present; no wording that implies a guest endorses or reviewed the product
- [ ] No transcript files copied into the output or the user's repo

## Handoff

- **Before this:** `/context-search` for earlier boards or reviews on the same doc.
- **After this:** revise the doc, then rerun with `seats:` set to the same board so the second report shows what moved. For a persona read on outbound copy, `/creative-agency`; for a custom panel that isn't drawn from the podcast, `/panel-builder`.
