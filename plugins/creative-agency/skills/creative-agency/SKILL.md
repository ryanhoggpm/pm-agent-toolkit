---
name: creative-agency
description: Run a marketing draft through a simulated focus group of buyer personas, choosing the panel and weights from who will read it, and return per-persona reactions, a conflict-resolving synthesis, a shipped-claims check, and a revised draft. Use when outbound copy, headlines, or a campaign piece needs a buyer's reaction before it's published or forwarded. Do NOT use for internal communications or PRD review; it judges marketing content against buyer personas only.
compatibility: Works in Chat, Cowork, and Claude Code.
---

# Creative Agency

Simulate a mixed-audience focus group for marketing content. Exists because category marketing is easy to write for a vendor echo chamber and hard to write for the people who actually buy and use the product. Done means: five sharp per-persona reactions, one weighted synthesis, and a revised draft that survived the claims check.

Two hard rules:

1. **Never invent product capabilities in a revised draft.** Every claim passes `templates/claims-register.md`; anything not in the register gets flagged, not passed.
2. **No content, no run.** If the user invokes without a draft, ask for it.

## Read first

| Source | Path | What to extract |
|---|---|---|
| Persona pool | `templates/personas.md` (user-filled) | The personas, when each one belongs, presets and weights, cringe triggers, humor registers |
| Claims register | `templates/claims-register.md` (user-filled) | What's claimable fully / conservatively / not at all |
| Output format | `templates/review-format.md` | Structure for the three-part output and headline mode |
| Messaging context | `context/strategy/` (positioning, messaging pillars) | Current pillars the revised draft must stay inside |
| Prior reviews | `outputs/creative-agency/` | Earlier runs on the same content; iterate, don't restart |

If the panel is only the shipped example (fictional Coppermine personas), say so and offer to build the user's real panel from the schema before running; running real copy through example personas produces confident nonsense. If the claims register is missing or stale (no update date within the product's release cycle), flag that the claims check is running blind.

## Modes

```
/creative-agency [content]                 full run, professional tone (default)
/creative-agency audience:"[who]" [content]  say who reads it (recommended)
/creative-agency panel:<preset> [content]  start from a named preset
/creative-agency weights:"Priya 50, ..."    exact panel, used as given
/creative-agency tone:peer [content]       peer tone
/creative-agency tone:full-voice [content] full-voice tone
/creative-agency headlines [list]          headline testing only
/creative-agency personas                  show the pool and presets, run nothing
/creative-agency claims-check [content]    register check only, no focus group
```

## The process

### 0. Choose the panel

Pick the panel for this draft before reviewing anything, and print it first so the user can override it.

1. **Read the brief.** From the request and the draft, work out the subject, who opens it first and who it gets forwarded to, the decision that reader makes, and whether it's public, forwardable, or internal. Ask only when the audience can't be inferred.
2. **Start from the closest preset** in `templates/personas.md`, or the one named with `panel:`.
3. **Seat 4 to 6 personas** whose "Include when" fits. Fewer loses the cross-pressure; more makes each weight too small to matter. A smaller pool seats everyone.
4. **Adjust the weights**, then normalize to 100:
   - The first reader is an executive: raise the decision-maker by 10, taken from the most hands-on seat.
   - The lead proof point comes from one buyer type: raise that seat by 5.
   - The draft makes security, audit, or compliance claims and can leave the company: the security seat gets at least 10.
   - No seat goes above 40, and a seat below 5 is dropped.
5. **Name the gaps.** When the real reader isn't in the pool, seat the nearest persona as a proxy, say so, and offer to write the missing one.

`weights:` skips steps 2 to 4. A personas file with weights but no presets is a single preset; use its weights as the starting point.

### 1. Per-persona review

Run every seated persona, highest weight first. Where subagents are available, run each seat as its own subagent in parallel, so no reaction is shaped by another; otherwise run them in sequence. For each: one-sentence overall read, one exact quote they'd cut with the reason in their voice, one exact quote they'd keep or share. Format per `templates/review-format.md`. Reactions must use the persona's own triggers from the panel file; a review that any persona could have given means the panel wasn't actually applied.

### 2. Synthesis

What's landing across personas; the specific conflict where one persona's needs work against another's; the resolution the weights dictate; and the claims-risk list, each violation citing the register line it breaks.

### 3. Revised draft

Rewrite incorporating the synthesis, at the requested tone. Flag deliberate tensions (serving the 40% persona at slight cost to the 25%) in bracketed notes after the draft, never inline. Apply the workspace writing rules (`.claude/rules/writing-style.md` or project instructions, when they exist) and any banned-word list the user's panel or style rules define.

## Tone calibration

- **`professional`** (briefs, datasheets, web copy): humor in word choice and subtext only; one knowing observation per section is the ceiling; the primary persona nods, doesn't laugh; specificity is the credibility signal.
- **`peer`** (technical blogs, conference content, social posts by humans): written as if the primary persona wrote it; dry wit visible; jargon appropriate and expected; the filter is lower, the facts aren't.
- **`full-voice`** (video scripts, event activations, community-forum register): the culture and humor on the surface, contempt for bad tools included; still factually accurate, the claims register applies at every tone.

## Headline mode

For each candidate: primary persona nod/cringe/neutral, budget-holder reads/skips, technical persona stays/leaves, one sentence each. Rank by weighted score, recommend one. Table format in `templates/review-format.md`.

## Worked example (fictional)

Coppermine Systems runs a launch-page paragraph through the example panel:

> **Panel.** Priya 40, Warren 25, Sam 20, Ingrid 10, Leo 5. Preset: `practitioner`. Adjusted for: nothing; it's public web copy read first by engineers. Proxies: none.

> Draft line: "Coppermine's next-generation platform delivers seamless zero-touch provisioning, so you're covered when the network goes down."

> **Priya (Sr NE, 40%)**
> Overall: Stopped reading in the first clause.
> Would cut: "next-generation... seamless", "two of my cringe words in nine words, and the disaster cliché to finish. A vendor who's never been paged."
> Would keep/share: "zero-touch provisioning", "real feature, just say what it does at 60 sites."

> **Synthesis (excerpt)**
> Conflict: Sam wants the API spec named in sentence one; Warren skips anything with a spec number in it.
> Resolution: 40/20 outweighs 25; lead technical, give Warren an outcomes line immediately after.
> Claims risk: none in this excerpt; register check passed.

> Revised: "Provision a new site before the courier's van leaves the parking lot. Zero-touch provisioning through the OpenAPI 3.1 API, with a fleet dashboard your ops manager can read without you translating."

## Don't rationalize

| If you're thinking | Do this instead |
|---|---|
| "The draft is short, skip straight to a revised version" | The per-persona pass IS the product. Without named reactions, the revision is just your taste with extra steps. |
| "This persona wouldn't care about this piece" | If they're seated, run them, briefly. "Warren skips this entirely" is a finding that changes where the piece gets used. |
| "The usual panel is fine for this one" | Check who reads it first. A partner page reviewed by a practitioner panel gets polished for the wrong person. |
| "The claim is probably shipped by now" | The register is the authority, not probability. Flag it; the user updates the register if reality moved. |
| "The personas agree, so no conflict section" | Unanimous panels usually mean the reviews were generic. Re-check reactions against each persona's specific triggers before accepting agreement. |
| "Full-voice tone means looser facts" | Tone changes the register of the writing, never the truth of the claims. |

## Exit checklist

Before presenting the output, verify:

- [ ] Panel table printed first, with weights summing to 100, the preset, the adjustments, and any proxy seats
- [ ] Every seated persona reviewed, with exact quotes from the actual draft (not paraphrases)
- [ ] Each reaction traces to that persona's defined triggers, not generic marketing critique
- [ ] Synthesis names a real conflict and resolves it by the stated weights
- [ ] Claims check ran against the register; violations cite the register line; register staleness flagged if applicable
- [ ] Revised draft contains no capability absent from the register's include lists
- [ ] Output follows `templates/review-format.md`; tension notes bracketed after the draft, not inline

## Handoff

- **Before this:** `/context-search` for current positioning and any prior review of the same content; a revised draft that contradicts the messaging pillars trades one problem for another.
- **After this:** publish, and when the user reports real audience reaction, log where the panel's prediction missed (in the workspace learning log, if one exists); persona files improve the same way skills do.
