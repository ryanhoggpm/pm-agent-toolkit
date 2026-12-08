# Guest Board: Fleet Copilot PRD (fictional example)

**Document:** [coppermine-fleet-copilot-prd.md](coppermine-fleet-copilot-prd.md) · **Run:** 2026-12-07 · **Board:** Hamel Husain, Ankur Goyal, Mahesh Yadav, Sachin Rekhi, Zach Lloyd

> Evidence from The Growth Podcast with Aakash Gupta (https://www.news.aakashg.com), via the free transcripts at https://github.com/aakashg/growth-podcast-transcripts. Seats report what guests said on the show, in third person, with timestamps. No guest reviewed or endorses this document. Coppermine Systems and its PRD are fictional. Transcripts are machine-made; check a quote against the episode before publishing it.

## Verdict

The PRD doesn't survive the board as written. It gates launch on one 300-prompt set that Engineering also tunes against, and it goes from spec to build with nothing put in front of fleet admins first. The change that matters most: add a short discovery phase before Q1 that produces both a tested prototype and a working eval loop, then rewrite §5 around that loop.

## The board

| Seat | Seated for | Matching turns | Episodes |
|---|---|---|---|
| Hamel Husain | evals, trust | 33 | 2025-07-11 |
| Ankur Goyal | evals, rollback, pricing, metrics | 32 | 2026-03-20 |
| Mahesh Yadav | breadth: evals, guardrails, prototyping, trust | 43 | 2025-09-13, 2026-04-20 |
| Sachin Rekhi | prototyping | 50 | 2026-01-26 |
| Zach Lloyd | AI pricing, agent UX | 9 | 2025-09-27 |

Seated from `board.py rank` over six topics: evals, pricing, human approval, prototyping, trust, success metric. Hamel Husain and Ankur Goyal are the top two eval specialists; Sachin Rekhi is the top prototyping specialist; Mahesh Yadav ranked second on breadth; Zach Lloyd was seated as the pricing dissent.

## Where the board agrees

- **§5 Evals: one frozen set used as a launch gate is the wrong shape.** Three seats, three different reasons. Tuning and gating on the same data overfits: "you have hill climbed against some data or something that doesn't generalize" (Hamel Husain, 2025-07-11, 00:33:42). The set should keep growing from live use: "the best teams don't think of evals as a gate. They think of it as a core part of their iterative loop of actually improving things" (Ankur Goyal, 2026-03-20, 00:47:48). And exact match misses what matters to the admin: "comparing to my ground truth here... is what a human will accept as is or they want to change" (Mahesh Yadav, 2026-04-20, 00:26:06).
- **§8 Plan: don't go from this spec straight to a build.** All five seats flag it; these three want a prototype first, and the eval seats want the eval system first (see the split below). "prototyping multiple solutions to multiple problems, testing them with customers, and then deciding what to go build in production" (Sachin Rekhi, 2026-01-26, 00:00:47); "The new world is the PM actually talks to customer two weeks, three weeks, creates a prototype." (Mahesh Yadav, 2025-09-13, 00:35:15); "maybe build it or build like a simple version of it or a lo-fi version of it" (Zach Lloyd, 2025-09-27, 00:35:59).
- **§9 Risks: the diff view isn't a trust plan.** It puts all the checking on the admin. "Models still love to hallucinate" (Ankur Goyal, 2026-03-20, 00:24:52); "These models don't know how your formats are, what your company needs, what your report needs." (Mahesh Yadav, 2025-09-13, 00:09:16).
- **§7 Success metrics: both metrics count usage, none count quality or retention.** Ankur Goyal's evidence argues for running the offline scorers on live traffic; Zach Lloyd's for watching revenue retention by cohort: "you want to make sure you're keeping a revenue you're getting and that you're, you know, on a cohort basis, improving" (Zach Lloyd, 2025-09-27, 00:19:42).

## Where the board splits

**Pricing: is a pure per-query meter right?** Ankur Goyal's evidence backs usage-only pricing; Braintrust dropped seats entirely: "It's just based on how many evals you run and how much data you log" (Ankur Goyal, 2026-03-20, 00:41:17). Zach Lloyd's evidence says a pure meter makes users ration the product: "the consumer is kind of like always like watching their meter and like feeling like i don't want to spend more money on this thing" (Zach Lloyd, 2025-09-27, 00:21:54), and Warp's answer is "a fixed price subscription plus an overages model that is more usage based" (Zach Lloyd, 2025-09-27, 00:21:54). What it means for this doc: §6 prices to cover model cost, while §7 needs 40% of admins using Copilot weekly. A meter works against that target. Decide which goal the price serves.

**What comes first: the eval system or the prototype?** Everyone rejects spec-to-build, but they disagree on the first artifact. The eval seats put the harness first: "a lot of upfront work went into constructing the eval system and it's really after that, that the team was able to iterate really fast" (Hamel Husain, 2025-07-11, 00:26:54), and "I think the modern PRD is an eval" (Ankur Goyal, 2026-03-20, 00:07:49). The prototyping seats put customers first: "iterate on the prototype maybe for two or three weeks. Then write a very small PRD with detailed user experience" (Mahesh Yadav, 2025-09-13, 00:36:07). What it means for this doc: the two can run together. Prototype sessions with admins produce exactly the traces and accept-or-edit judgments the eval set is missing.

**Rollback: the admin's job or the product's?** The PRD leaves rollback out of scope, and Zach Lloyd's evidence supports a person driving each change: "a person behind a keyboard is saying, do this, do that, make this change for me" (Zach Lloyd, 2025-09-27, 00:30:26). Ankur Goyal's treats revert as part of any AI-made change: "if it updates the prompt or it updates the score or something in a way that doesn't make a whole lot of sense, you can always revert back" (Ankur Goyal, 2026-03-20, 00:37:05). Mahesh Yadav's adds a check after the action: "checking by feedback, did we achieve the goal or not" (Mahesh Yadav, 2025-09-13, 01:00:18).

## Fix list

1. **§8 Plan: add a 3-week discovery phase before Q1.** Prototype two or more Copilot designs (the chat panel and an in-template assist) with 5 to 8 fleet admins, and log every generated template and whether the admin accepted or edited it. Why: Sachin Rekhi, Mahesh Yadav, Zach Lloyd; feeds fix 2 for Hamel Husain and Ankur Goyal.
2. **§5 Evals: rebuild around a loop, not a gate.** Fleet admins label the set, not Engineering. Split it into tuning and held-out, add cases outside the 40 supported changes that should fail today, add acceptance rate alongside exact match, and route live failures back into the set. Why: Hamel Husain, Ankur Goyal, Mahesh Yadav.
3. **§2 and §4 Solution and scope: bring rollback in, and add limits and a post-apply check.** State what Copilot may never change, stage changes through a test device, and confirm the intended state after apply. Why: Mahesh Yadav, Ankur Goyal.
4. **§6 Pricing: price against the §7 target, not just model cost.** Evaluate a base subscription plus overages, and an outcome-based option (per successful change), against per-query. Why: Zach Lloyd, Sachin Rekhi; Ankur Goyal's evidence is the case for keeping usage pricing in the mix.
5. **§7 Success metrics: add an online quality metric and a retention metric.** Accept-without-edit rate on live traffic, scored the same way as offline, plus 90-day retention of weekly users. Why: Ankur Goyal, Zach Lloyd, Mahesh Yadav.

## Uncovered

§3 Users had no evidence from any seat. §1 Problem had one seat (Zach Lloyd, Holds). Neither is a pass; the board just didn't cover them.

## Seat reviews

### Hamel Husain
**Seated for:** evals, trust (hallucination); no evidence surfaced for pricing, human approval, prototyping, or success metrics
**Overall:** The eval plan starts from real failures, but it hands annotation to Engineering, tunes and gates launch on the same 300 cases, and treats the diff view as the trust mechanism, all of which run against Hamel Husain's stated practice.

| Doc section | Verdict | Evidence |
|---|---|---|
| §5 Evals (who builds it) | Conflicts | "You want your domain expert inside the inner loop. So what you don't want to do is give your developer the task of annotating your data" (Hamel Husain, 2025-07-11, 00:25:41). Fleet admins and support engineers, not Engineering, should own labeling and judging the 300 cases. |
| §5 Evals (tune and gate on one set) | Conflicts | "you have hill climbed against some data or something that doesn't generalize" (Hamel Husain, 2025-07-11, 00:33:42). Engineering tunes prompts and retrieval against the same set that decides launch, so 90% can reflect overfitting. A held-out split is missing. |
| §5 Evals (what gets measured) | Gap | "instead of just being paranoid and sort of, you know, working yourself up about like what can go wrong, you should be grounding it in things that are going wrong" (Hamel Husain, 2025-07-11, 01:04:24). Ticket-sourced prompts fit, but no error analysis of Copilot's own outputs is planned, and exact-match alone won't name failure modes. |
| §5 Evals (launch threshold) | Gap | "if you're getting 100% accuracy in your evals, it's likely your evals are worthless because they are providing you with no signal" (Hamel Husain, 2025-07-11, 00:36:21). A single pass bar says nothing about whether the set still discriminates good configs from bad ones. |
| §9 Risks (trust in generated configs) | Gap | "how do I make this judge a proxy of me? And how do I trust it? Almost like an employee. And so the only way to do that is to check it." (Hamel Husain, 2025-07-11, 00:18:20). The diff view puts trust on the admin; no step measures whether the checks themselves agree with an expert. |
| §8 Plan (spec straight to build) | Gap | "a lot of upfront work went into constructing the eval system and it's really after that, that the team was able to iterate really fast" (Hamel Husain, 2025-07-11, 00:26:54). Q1 builds the panel and apply flow with no eval-system milestone ahead of it. |
| §6 Pricing | No evidence | |
| §2 Solution / §4 Scope (Confirm, rollback out) | No evidence | |
| §7 Success metrics | No evidence | |

**Strongest pushback:** Split the 300 cases into a tuning set and a held-out launch set, and put fleet admins in charge of labeling. "you have a test data set of cases that you want to do well on in your evals and you use the same data as few shot examples in your prompt" (Hamel Husain, 2025-07-11, 00:33:42).
**Where this seat would side with the doc:** The binary exact-match check matches his stance on scoring. "non-binary evals, like ratings of one to five, that is a smell of intellectual laziness" (Hamel Husain, 2025-07-11, 00:11:37).
**Links:** https://www.youtube.com/watch?v=g_3LJ2QBOQE

### Ankur Goyal
**Seated for:** evals, pricing, human approval, prototyping, trust, success metric
**Overall:** The PRD treats evals as a one-time launch gate on a fixed ticket set, while Goyal described evals as a daily loop fed by production logs, so §5, §7 and §8 fall short of his stated practice even though the usage-based pricing lines up.

| Doc section | Verdict | Evidence |
|---|---|---|
| §5 Evals | Conflicts | "the best teams don't think of evals as a gate. They think of it as a core part of their iterative loop of actually improving things" (Ankur Goyal, 2026-03-20, 00:47:48), the 90% exact-match launch gate is exactly the gate framing he argued against. |
| §5 Evals | Gap | "it becomes a really good flywheel for you to find examples that are worth including in your offline eval" (Ankur Goyal, 2026-03-20, 00:46:20), the 300-prompt set is frozen from last year's tickets with no path for live Copilot failures to flow back in. |
| §5 Evals | Gap | "one of the most important things is to have evals that fail. If you only have evals that succeed, then you don't know what problems there are" (Ankur Goyal, 2026-03-20, 00:39:12), the set has no cases beyond the 40 in-scope changes, so it can't show what Copilot can't do yet. |
| §6 Pricing | Holds | "we removed user-based pricing. So there's no user-based pricing. It's just based on how many evals you run and how much data you log" (Ankur Goyal, 2026-03-20, 00:41:17), per-query billing matches his usage model, though his stated reason was wider access, not covering model cost. |
| §2 Solution | Holds | "We can hit accept and it will update it" (Ankur Goyal, 2026-03-20, 00:36:01), his own agent proposes an edit and a human accepts it, the same shape as Copilot's diff plus Confirm. |
| §4 Scope (rollback out) | Gap | "all of this is versioned in brain trust. So if it updates the prompt or it updates the score or something in a way that doesn't make a whole lot of sense, you can always revert back" (Ankur Goyal, 2026-03-20, 00:37:05), he treats revert as built in for AI-made changes; the PRD pushes it onto the admin. |
| §8 Plan | Conflicts | "I think the modern PRD is an eval ... they go from providing kind of a qualitative spec that no one really follows" (Ankur Goyal, 2026-03-20, 00:07:49), Q1 builds straight from this written spec with no eval-first iteration step. |
| §8 Plan | Gap | "I think you should just jump in and then start iterating" (Ankur Goyal, 2026-03-20, 00:40:06), the plan has no offline experiment phase before the Q2 beta. |
| §9 Risks | Gap | "Models still love to hallucinate" (Ankur Goyal, 2026-03-20, 00:24:52), the only trust mitigation is the diff view; nothing scores live outputs after launch. |
| §7 Success metrics | Gap | "we run the same score online and we consistently see the result is 0.3, that means that maybe it's not actually working as well in the real world" (Ankur Goyal, 2026-03-20, 00:45:27), both metrics count usage; neither tracks online quality scores against the offline set. |

**Strongest pushback:** Replace the 90% exact-match launch gate in §5 with a standing eval loop that runs scorers on live Copilot logs and feeds failures back into the set. "online evals are taking these scorers that we build and running them on your real live user logs" (Ankur Goyal, 2026-03-20, 00:45:27)
**Where this seat would side with the doc:** §6 usage-based pricing. "It's just based on how many evals you run and how much data you log" (Ankur Goyal, 2026-03-20, 00:41:17)
**Links:** https://www.youtube.com/watch?v=71qvIkO9d_A

### Mahesh Yadav
**Seated for:** evals, human approval and guardrails, prototyping, trust (pricing and success metrics: no evidence)
**Overall:** The PRD has the eval set Mahesh Yadav expects, but it skips the prototype-first loop he describes and lacks the guardrails and post-action goal check he treats as core agent ingredients.

| Doc section | Verdict | Evidence |
|---|---|---|
| §5 Evals | Gap | "comparing to my ground truth here... is what a human will accept as is or they want to change" (Mahesh Yadav, 2026-04-20, 00:26:06), his eval scores whether a human would accept the output; 90% exact match on 300 tickets never measures whether admins accept or edit the generated template. |
| §6 Pricing | No evidence | No turn in the evidence addresses usage-based or per-query pricing. |
| §2 Solution / §4 Scope | Gap | "guardrails, which is what you should do and what you can't do. Or putting all the checks and laws. Or even checking by feedback, did we achieve the goal or not" (Mahesh Yadav, 2025-09-13, 01:00:18), Copilot has a Confirm click but no stated limits on what it may change and no check after apply that the change worked, which matters more with rollback out of scope. |
| §2 Solution (apply to devices) | Gap | "the ability to sandbox these agents in a controlled way that's an unsolved problem" (Mahesh Yadav, 2026-04-20, 00:00:25), the PRD applies generated configs straight to selected production devices with no sandbox or test-device step. |
| §7 Success metrics | No evidence | No turn in the evidence addresses adoption targets or a north star metric. |
| §8 Plan | Conflicts | "The new world is the PM actually talks to customer two weeks, three weeks, creates a prototype." (Mahesh Yadav, 2025-09-13, 00:35:15), Q1 has Engineering building from this spec with no prototype shown to admins first. |
| §9 Risks | Gap | "These models don't know how your formats are, what your company needs, what your report needs." (Mahesh Yadav, 2025-09-13, 00:09:16), the trust mitigation is a diff view only; nothing grounds Copilot in each fleet's actual configurations, the failure his demo shows when the answer "doesn't talk about my contracts" (Mahesh Yadav, 2026-04-20, 00:18:01). |

**Strongest pushback:** Put a prototype in front of fleet admins before Engineering builds from the spec in Q1. Mahesh Yadav's sequence is to "iterate on the prototype maybe for two or three weeks. Then write a very small PRD with detailed user experience" (Mahesh Yadav, 2025-09-13, 00:36:07).

**Where this seat would side with the doc:** Defining the eval set before engineering hand-off matches his short-PRD recipe, which ends with "evaluations, which is how we're going to evaluate what is the quality expectation" (Mahesh Yadav, 2025-09-13, 00:36:07).

**Links:** https://www.youtube.com/watch?v=cddB0JA5kAg (2025-09-13), https://www.youtube.com/watch?v=PL7908aNeSE (2026-04-20)

### Sachin Rekhi
**Seated for:** prototyping (§8 Plan), with what the evidence says about §2 Solution and §6 Pricing; no evidence on evals, human approval, trust or success metrics
**Overall:** The PRD goes from a written spec straight to an engineering build of one solution, which is the opposite of the prototype-and-test discovery loop Sachin Rekhi describes.

| Doc section | Verdict | Evidence |
|---|---|---|
| §2 Solution | Gap | "AI shouldn't be used just to create one output. We should be using it to create multiple outputs" (Sachin Rekhi, 2026-01-26, 00:09:36). The PRD commits to one design (a chat panel) with no alternative entry points explored. |
| §4 Scope (rollback out) | No evidence | Nothing in his turns covers human approval, guardrails or rollback. |
| §5 Evals | No evidence | His turns don't discuss eval sets or accuracy thresholds. |
| §6 Pricing | Gap | Rekhi lists a question a good PRD should answer: "How is this going to improve our monetization position by adding this feature functionality to the product?" (Sachin Rekhi, 2026-01-26, 00:55:00). §6 treats the price only as cover for model costs. |
| §7 Success metrics | No evidence | His adoption remarks are about AI prototyping tools spreading through existing vendors, not about product success metrics. |
| §8 Plan | Conflicts | "prototyping multiple solutions to multiple problems, testing them with customers, and then deciding what to go build in production" (Sachin Rekhi, 2026-01-26, 00:00:47). Q1 skips this and builds from the spec. |
| §8 Plan | Gap | "not only am I prototyping interactions, I am literally able to see the different output coming from different models" (Sachin Rekhi, 2026-01-26, 00:37:04). A working Copilot prototype could show admins real generated templates before Q1 build work starts. |
| §9 Risks (trust) | No evidence | Nothing on hallucination or trust in generated output. |

**Strongest pushback:** Add a discovery phase before Q1: functional prototypes of more than one Copilot design, put in front of fleet admins, so the build starts from what Rekhi calls "a problem solution pair that's already vetted based on the fact that people have tried it out" (Sachin Rekhi, 2026-01-26, 00:02:45).
**Where this seat would side with the doc:** Having Engineering build the production version: "when you hand it off to engineering... our engineers can then do that work and translate this prototype into production level code" (Sachin Rekhi, 2026-01-26, 00:52:34). He'd want the prototype to come first, though.
**Links:** https://www.youtube.com/watch?v=74kamD2jUng

### Zach Lloyd
**Seated for:** pricing, prototyping, human approval, success metric (evals and trust: no evidence)
**Overall:** Zach Lloyd's practice supports the problem framing and confirm-before-apply flow, but conflicts with the chat-panel surface and pure per-query pricing, and argues for prototyping before a Q1 build-from-spec.

| Doc section | Verdict | Evidence |
|---|---|---|
| §1 Problem | Holds | "any place where the sort of like prior solution involved expressing something complicated using like some sort of, you know, either spreadsheet formulas or code" (Zach Lloyd, 2025-09-27, 00:14:30), hand-written config templates and syntax lookup fit this pattern. |
| §2 Solution | Conflicts | "an overlay of chat is like a very kind of thin differentiator or moat" (Zach Lloyd, 2025-09-27, 00:16:38), Fleet Copilot is specified as a chat panel bolted onto the console rather than intent expressed inside the existing template and push workflow. |
| §2 Solution / §4 Scope (human approval) | Holds | "a person behind a keyboard is saying, do this, do that, make this change for me" (Zach Lloyd, 2025-09-27, 00:30:26), the admin-driven Confirm step matches the interactive, human-orchestrated phase he describes. Rollback: No evidence. |
| §5 Evals | No evidence | Zach Lloyd's episode does not cover eval sets or launch accuracy thresholds. |
| §6 Pricing | Conflicts | "the consumer is kind of like always like watching their meter and like feeling like i don't want to spend more money on this thing" (Zach Lloyd, 2025-09-27, 00:21:54), a pure $0.02 per-query meter invites exactly this hesitation and works against the 40% weekly-use goal. |
| §6 Pricing (outcome option) | Gap | "you have a more measurable outcome, especially one where it's an outcome that the agent can do on its own, like resolving a customer service ticket" (Zach Lloyd, 2025-09-27, 00:21:54), a successfully applied config change is a measurable outcome the PRD never considers pricing on. |
| §7 Success metrics | Gap | "you want to make sure you're keeping a revenue you're getting and that you're, you know, on a cohort basis, improving" (Zach Lloyd, 2025-09-27, 00:19:42), both metrics count usage; neither tracks cohort retention or willingness to pay. |
| §8 Plan | Gap | "instead of writing a PRD for your next thing that you are, you know, product managing ... maybe build it or build like a simple version of it or a lo-fi version of it" (Zach Lloyd, 2025-09-27, 00:35:59), Q1 goes straight from this spec to a full build with no prototype step. |
| §9 Risks (model cost) | Holds | "The third thing is margins. And this is probably the hardest thing if you're at the app layer right now." (Zach Lloyd, 2025-09-27, 00:19:42), the PRD is right to name model cost as a top risk. |
| §9 Risks (trust) | No evidence | Zach Lloyd's episode does not address hallucination or trust in generated output. |

**Strongest pushback:** Replace the pure per-query meter with a base subscription plus usage overages, the model Zach Lloyd says Warp is betting on: "our kind of best guess on this is like a fixed price subscription plus an overages model that is more usage based" (Zach Lloyd, 2025-09-27, 00:21:54).
**Where this seat would side with the doc:** Tying revenue to usage so heavy users don't erode margin: "You really want something where as the usage grows, you make more money, not less." (Zach Lloyd, 2025-09-27, 00:20:49)
**Links:** https://www.youtube.com/watch?v=qMfdPodjfmA

## Quote check

```
$ python3 scripts/board.py verify fleet-copilot-board-2026-12-07.md
62/62 quotes verified.
```
