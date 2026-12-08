# PRD: Fleet Copilot (fictional example)

**Company:** Coppermine Systems (fictional), B2B device management for retail and logistics fleets
**Status:** Draft for review · **Owner:** Product, Fleet Platform

*Coppermine is the toolkit's fictional company. This PRD has gaps on purpose, so the guest board has something to find.*

## 1. Problem

Fleet admins manage 2,000 to 40,000 edge devices each. Changing a configuration across a site group means writing a template, testing it on one device, and pushing it in waves. Admins tell us this takes 2 to 4 hours per change and that most of that time goes into looking up syntax.

## 2. Solution

Fleet Copilot is a chat panel in the Coppermine console. The admin describes the change in plain language ("block telnet on all Dallas stores"), Copilot writes the configuration template, shows a diff, and applies it to the selected devices when the admin clicks Confirm.

## 3. Users

Fleet admins at mid-market and enterprise accounts. Secondary: support engineers who answer configuration tickets.

## 4. Scope

In: generating templates for the 40 most common configuration changes, explaining existing configurations, applying changes on Confirm.
Out: rollback (the admin can push the previous template), multi-step changes, scheduling.

## 5. Evals

We will build a set of 300 prompts from last year's support tickets, each with the correct template. Engineering will tune prompts and retrieval against this set. We launch when Copilot reaches 90% exact-match accuracy on the set.

## 6. Pricing

Copilot is an add-on at $0.02 per query, billed monthly with usage. This keeps us covered on model costs as usage grows.

## 7. Success metrics

- 40% of active admins use Copilot weekly by the end of Q3.
- 1,000 queries per day across all accounts by launch plus 90 days.

## 8. Plan

- Q1: Engineering builds the chat panel, template generation and the apply flow from this spec.
- Q2: Beta with 10 accounts.
- Q3: General availability.

## 9. Risks

- Model costs could exceed the per-query price. Mitigation: per-query pricing.
- Admins may not trust generated configs. Mitigation: the diff view.
