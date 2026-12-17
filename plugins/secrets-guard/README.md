# secrets-guard

A hook that stops Claude from printing a secrets file into the conversation, where its contents stay in the transcript. It checks every Bash, Read, and Grep call before it runs, and denies the ones that would show what's in `.env`, `.env.*`, or `secrets.env`.

It blocks tool calls, so it's a separate plugin that you choose to install. The `pm-agent-toolkit` bundle doesn't include it.

## What it does

| Denied | Allowed |
|---|---|
| `cat .env`, `grep KEY .env`, the Read tool on `.env` | `set -a; . .env; set +a`, `docker run --env-file .env app` |
| `cat $(echo .env)`, `ls .env \| xargs cat` | `ls -la .env`, `find . -name '.env*'`, `git check-ignore .env` |
| `cp .env notes.txt` | `cp .env .env.bak`, `cp .env.example .env` |
| `. .env; env`, `. .env; echo $DATABASE_URL`, `node --env-file=.env -p process.env` | `grep -oE '^[A-Za-z_][A-Za-z0-9_]*=' .env` (names only) |
| `. .env; echo $PASS \| cat` | `. .env; echo $PASS \| ssh host 'sudo -S make'`, `. .env; echo $PASS > pass.txt` |
| `cat .e*`, `cat .e"n"v`, `cat $'\x2eenv'` | `echo .env >> .gitignore`, a commit message that mentions `.env` |

Templates such as `.env.example` and `.env.sample` are never blocked. When it denies a call, Claude gets the reason and a safe way to do the same job.

## Install

```
/plugin marketplace add ryanhoggpm/pm-agent-toolkit
/plugin install secrets-guard@pm-agent-toolkit
```

It needs `python3` on the path, and nothing else. On native Windows, run Claude Code under WSL.

**By hand.** Copy `hooks/secrets-guard.py` into your project's `.claude/hooks/` and add this to `.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash|Read|Grep", "hooks": [
        { "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/secrets-guard.py" }
      ] }
    ]
  }
}
```

**Other file names.** Add them to the `env` block in `.claude/settings.json`:

```json
{ "env": { "SECRETS_GUARD_NAMES": "prod.env,credentials.json" } }
```

## What it can't do

It catches accidents. It isn't a security boundary, and someone trying to get around it will. It won't notice:

- a script that opens the file itself, such as `python3 app.py` printing its own config
- a script on the far end of `ssh` or `sudo -S` that prints what it receives
- a program that shows a value it was given, such as `curl -v` printing the headers it sends
- a copy made earlier under a name it doesn't know
- a search over a whole folder that happens to include the file, such as `grep -r KEY .`
- secrets in the environment before the command ran

Keep real credentials in a secrets manager, and rotate anything that does reach a transcript. A payload the hook can't parse is let through, so it can't lock you out of a session. If a check fails partway, only calls that name a secrets file are denied.

The cases it's tested against are in [tests/test_secrets_guard.py](../../tests/test_secrets_guard.py). If it blocks something harmless or misses something it shouldn't, open an issue with the command.
