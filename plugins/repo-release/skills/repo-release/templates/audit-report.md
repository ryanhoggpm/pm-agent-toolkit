# Audit report format

One table, worst verdict first, then one line for the repos that need nothing. Print it in the conversation; save it only when asked.

```
| Repo | Verdict | State | Proposed action |
|---|---|---|---|
| [name] | [verdict] | [version file and value, newest tag and date, commits since, Unreleased state] | [one action] |

[N] more are current: [names].
[Rows fetched more than 7 days ago, and that they may be out of date.]
```

## What each verdict calls for

| Verdict | Meaning | Propose |
|---|---|---|
| MISMATCH | The version file disagrees with the newest tag and isn't a bump staged ahead of it | Find which one is right. Usually a missed tag or a missed version bump |
| RELEASE-DUE | Releasable commits since the newest tag | With the kit: merge the open release PR if it should ship. Without it: `cut`, then `init` |
| NO-TAGS | Declares a version, never tagged | `init` before it's shared. Local-only repo: note it, no action until it has a remote |
| NO-VERSION | Nothing declares a version | `init`, or add it to `exempt` in the config with a reason |
| OK, EXEMPT, ARCHIVED | Nothing to do | Count them in the closing line |
