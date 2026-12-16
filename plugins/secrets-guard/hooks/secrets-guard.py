#!/usr/bin/env python3
"""Secrets guard. PreToolUse hook for Bash, Read and Grep.

Denies a tool call that would print a secrets file (.env, .env.*, secrets.env)
into the conversation, where it stays in the transcript. Standard library only.

Read and Grep are denied when they name a secrets file. For Bash, the command is
split into segments the way a shell would, and a segment that names a secrets
file must match a known-safe shape. Anything else is denied, with a reason Claude
can act on. Safe shapes:

  load        source .env   set -a; . .env; set +a   docker run --env-file .env app
  names only  grep -oE '^[A-Za-z_][A-Za-z0-9_]*=' .env   cut -d= -f1 .env
  one name    grep -q '^NAME=' .env
  metadata    test -f, ls, stat, find, realpath, touch, chmod, rm
  copy        to another protected name or a directory: cp .env backup/
  write       cp .env.example .env   echo X=1 >> .env
  git         add, rm, mv, status, check-ignore, ls-files, commit -m
  text        echo, printf, a heredoc written to a file, a grep pattern

A shape that prints the file's *name* is denied when the name feeds another
command, as in `ls .env | xargs cat` or `cat $(echo .env)`.

SECRETS_GUARD_NAMES adds file names, comma-separated: "prod.env,credentials.json".

It's a guardrail against accidents, not a wall. A script that opens the file, a
copy made earlier under another name, or a grep over a whole directory gets past
it. Fails open on a payload it can't parse, so it can't brick a session.
"""
import fnmatch
import json
import os
import re
import shlex
import sys

EXTRA = [n.strip() for n in os.environ.get("SECRETS_GUARD_NAMES", "").split(",") if n.strip()]
NAMES = ["secrets.env", *EXTRA]
SECRET = re.compile(
    r"(?<![\w-])(?:" + "|".join(re.escape(n) for n in NAMES) + r")(?![\w-])"
    r"|(?<!\w)\.env(?!\.(?:example|sample|template|dist|defaults)\b)(?:\.[\w-]+)?(?![\w-])"
)
GLOB_TARGETS = (".env", ".env.local", *NAMES)

# A plain path word, with an optional $VAR in it. No glob, brace, redirect or
# substitution can appear inside one.
P = r"[\w./~$:@+-]+"
FLAGS = r"(?:\s+-[a-zA-Z]+)*"

# Whole-segment shapes that never print the file's values.
SAFE = [re.compile(s + r"\s*$") for s in (
    rf"^(?:source|\.)\s+{P}(?:\s+2>\s*/dev/null)?",
    rf"^grep\s+-(?:oE|Eo)h?\s+\^\[A-Za-z_\]\[A-Za-z0-9_\]\*=\s+{P}",
    rf"^cut\s+-d\s*=\s+-f\s*1\s+{P}",
    rf"^grep\s+-[qc]\s+\^[A-Za-z_][A-Za-z0-9_]*=\s+{P}",
    rf"^(?:test|\[\[?)\s+(?:!\s+)?-[efrsLdh]\s+{P}(?:\s+\]\]?)?",
    rf"^(?:touch|rm{FLAGS}|chmod\s+[\w+=,-]+|chown\s+[\w:.-]+)(?:\s+{P})+",
    rf"^git\s+(?:add|rm|mv)(?:\s+--?[\w-]+)*(?:\s+{P})+",
    r"^git\s+commit\b(?!.*\s(?:-[a-zA-Z]*[FCt]|--file|--template|--reuse-message)\b)[^<\n]*",
    r"^#[^\n]*",
)]
# Safe on their own, but they print the file's name for another command to use.
PRINTS_NAME = [re.compile(s + r"\s*$") for s in (
    r"^(?:ls|readlink|realpath|stat)(?:\s+[\w./~$:@+%=*?-]+)+",
    r"^git\s+(?:status|check-ignore|ls-files)(?:\s+[\w./~$:@+*?-]+)*",
    r"^(?:echo|printf)\s+[^<\n]*",
    r"^find\b(?!.*\s-(?:exec|execdir|ok|okdir|fprint\w*|fls)\b)[^<>\n]*",
)]
LOADS = re.compile(rf"^(?:source|\.)\s+{P}")
LEAD = re.compile(r"^(?:[({!]\s*|(?:then|do|else|if|while|time)\s+|set\s+-a\s+|\w+=[^\s;]*\s+)+")
CONSUMES = re.compile(r"\b(?:xargs|parallel|read|eval|source|(?:ba|z|da|k)?sh|python3?|perl|ruby|node)\b")
TRACE = re.compile(r"^set\s+-\w*[xv]|^set\s+-o\s+(?:xtrace|verbose)|^(?:ba|z|da|k)?sh\s+-\w*[xv]")
DUMP = re.compile(r"^(?:env|printenv(?:\s+\w+)?|export(?:\s+-p)?|declare(?:\s+-\w+)?|typeset(?:\s+-\w+)?|set)\s*(?:>.*)?$")
ECHOES_VALUE = re.compile(r"^(?:echo|printf)\b.*\$\{?\w*(?:KEY|TOKEN|SECRET|PASS|PWD|CRED)", re.I)
ENV_FILE = re.compile(rf"\s--env-file(?:=|\s+){P}")
ENV_FILE_TOOLS = re.compile(r"^(?:docker|podman|docker-compose|node|bun|deno|uv|npx)\b")
PRINTS_CONFIG = re.compile(r"\s(?:env|printenv|config|convert|set)(?:\s|$)")
WRITES_TO = re.compile(rf"(?<![<&\d])\d?>>?\s*({P})")
INTERPRETS = re.compile(r"(?:\b(?:ba|z|da|k)?sh\s+-\w*c\b|\beval\b|/dev/stdin|\bpython3?\s+-c\b)")

REASON = (
    "Blocked by the secrets-guard plugin: this {tool} call would print a secrets file "
    "({hit}) into the conversation. To use a value, load the file without printing it "
    "(`set -a; . ./FILE; set +a`) and refer to $NAME. To list variable names only: "
    "grep -oE '^[A-Za-z_][A-Za-z0-9_]*=' FILE. If the command only mentions the file name "
    "in text, write that text with the Write tool. Blocked part: {seg}"
)


def decode_ansi_c(command):
    r"""Replace $'...' with the text the shell would produce: $'\x2eenv' -> '.env'."""
    def decode(m):
        def esc(e):
            s = e.group(0)
            if s[1] in "xuU":
                return chr(int(s[2:], 16)) if int(s[2:], 16) < 0x110000 else " "
            if s[1] in "01234567":
                return chr(int(s[1:], 8))
            return " " if s[1] in "abeEfnrtv" else s[1]
        text = re.sub(r"\\(?:x[0-9a-fA-F]{1,2}|u[0-9a-fA-F]{1,4}|U[0-9a-fA-F]{1,8}|[0-7]{1,3}|.)",
                      esc, m.group(1), flags=re.S)
        # Keep what can form a path or a word; nothing that changes the parse.
        return "'" + re.sub(r"[^\w./~ =-]", " ", text) + "'"
    return re.sub(r"\$'((?:\\.|[^'\\])*)'", decode, command, flags=re.S)


def drop_heredoc_text(command):
    """Remove heredoc bodies that are only text: written to a file or a message."""
    if INTERPRETS.search(command):
        return command

    def repl(m):
        before = command[:m.start()]
        word = re.split(r"\$\(|[;&|\n(`]", before)[-1].split()
        quoted, rest, body = m.group(1), m.group(3), m.group(4) or ""
        inert = quoted or not re.search(r"\$\(|`", body)
        if word and word[0] in ("cat", "tee", "git", "gh") and "|" not in rest and inert:
            return " " + rest + "\n"
        return m.group(0)
    return re.sub(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n(.*?\n)??[ \t]*\2(?=\s|\)|$)", repl, command, flags=re.S)


def split_shell(command):
    """[(text, depth, separator)] split where a shell would, or None if unbalanced.

    depth is how many command substitutions enclose the segment; separator is the
    operator that ended it. Single quotes protect everything; double quotes
    protect everything but $( ) and backticks.
    """
    out, buf, stack, i = [], [], [], 0

    def flush(sep):
        out.append(("".join(buf), sum(1 for s in stack if s != '"'), sep))
        buf.clear()

    while i < len(command):
        c, two = command[i], command[i:i + 2]
        ctx = stack[-1] if stack else ""
        if c == "\\":
            buf.append(two)
            i += 2
            continue
        if two == "$(":
            flush("$(")
            stack.append(")")
            i += 2
            continue
        if c == "`":
            flush("`")
            stack.pop() if ctx == "`" else stack.append("`")
        elif c == '"':
            stack.pop() if ctx == '"' else stack.append('"')
            buf.append(c)
        elif ctx == '"':
            buf.append(c)
        elif c == "'":
            end = command.find("'", i + 1)
            if end < 0:
                return None
            buf.append(command[i:end + 1])
            i = end
        elif c == ")" and ctx == ")":
            flush(")")
            stack.pop()
        elif two in ("&&", "||"):
            flush(two)
            i += 1
        elif c in ";|\n" or (c == "&" and command[i - 1:i] != ">" and command[i + 1:i + 2] != ">"):
            flush(c)
        else:
            buf.append(c)
        i += 1
    if stack:
        return None
    flush("")
    return out


def split_naive(command):
    """Split at every operator, quoted or not. Stricter; the fallback."""
    nested = re.search(r"\$\(|`|\|", command)
    return [(s, 1 if nested else 0, "") for s in re.split(r"\|\||&&|;|\||\n|\$\(|`", command)]


def unquote(s):
    """What the shell sees after quote and backslash removal: .e"n"v -> .env"""
    return re.sub(r"\\(.)", r"\1", s.replace('"', "").replace("'", ""), flags=re.S)


def brace_expand(word, limit=256):
    """Comma brace expansion, enough to see {.,}env -> .env env"""
    m = re.search(r"\{([^{}]*,[^{}]*)\}", word)
    if not m:
        return [word]
    out = []
    for part in m.group(1).split(","):
        out += brace_expand(word[:m.start()] + part + word[m.end():], limit)
        if len(out) >= limit:
            break
    return out[:limit]


def names_secret(text):
    """The secrets file a piece of shell text names, directly or by expansion."""
    m = SECRET.search(text)
    if m:
        return m.group(0)
    for word in re.split(r"[\s;&|()<>`]+", text):
        for w in brace_expand(word) if "{" in word else [word]:
            if w != word and SECRET.search(w):
                return word
            base = w.rsplit("/", 1)[-1]
            if re.search(r"[*?\[]", base) and re.search(r"\.e|secret|cred", base) \
                    and any(fnmatch.fnmatch(t, base) for t in GLOB_TARGETS):
                return word
    return None


def grep_pattern_only(segment):
    """True when a grep names the file in its pattern and searches other files."""
    try:
        words = shlex.split(segment)
    except ValueError:
        return False
    if not words or words[0] not in ("grep", "egrep", "fgrep"):
        return False
    rest = words[1:]
    while rest and rest[0].startswith("-"):
        if not re.fullmatch(r"-[nEFGPiclowhHsqvxaIz]+|-[ABCm]\d+|--color(?:=\w+)?", rest[0]):
            return False
        rest = rest[1:]
    return bool(rest) and all(
        re.fullmatch(r"[\w./@%+=:,~][\w./@%+=:,~-]*", w) and not SECRET.search(w) for w in rest[1:])


def copy_is_safe(text):
    """cp, mv, ln, rsync: a secrets source must land on a protected name or in a directory."""
    m = re.match(rf"^(?:cp|mv|ln|rsync|install)((?:\s+--?[\w=-]+)*)((?:\s+{P})+)\s*$", text)
    if not m or "=" in m.group(1).replace("--modify-window=", ""):
        return False
    *sources, dest = m.group(2).split()
    if re.match(r"/(?:dev|proc)/", dest):
        return False
    if not any(SECRET.search(s) for s in sources):
        return True
    return dest.endswith("/") or dest in (".", "..") or bool(SECRET.search(dest.rsplit("/", 1)[-1]))


def check_command(command):
    """(hit, segment) for the first part that would print a secrets file, else None."""
    command = drop_heredoc_text(decode_ansi_c(command))
    if not names_secret(unquote(command)):
        return None
    if re.search(r"[<>]\(", command):
        return names_secret(unquote(command)), "process substitution next to a secrets file"

    parts = split_shell(command)
    # A newline inside a segment means quoting the parser may have misread, such
    # as an apostrophe in a comment.
    if parts is None or any("\n" in t.strip() and names_secret(unquote(t)) for t, _, _ in parts):
        parts = split_naive(command)

    segments = [(raw.strip(), LEAD.sub("", unquote(raw.strip())).strip(), depth, sep)
                for raw, depth, sep in parts]
    if any(LOADS.match(text) and names_secret(text) for _, text, _, _ in segments):
        for raw, text, _, _ in segments:
            if DUMP.match(text) or TRACE.match(text) or ECHOES_VALUE.match(text):
                return "a loaded secrets file", raw[:160]
        if re.search(r"(?:^|[;&|\s])set\s+-(?!a\b)\w*[xv]", unquote(command)):
            return "a loaded secrets file", "shell tracing"

    for n, (raw, text, depth, sep) in enumerate(segments):
        # Writing to the file doesn't print it. `<>` opens for reading too.
        text = WRITES_TO.sub(lambda m: " " if not re.match(r"/(?:dev|proc)/", m.group(1)) else m.group(0), text)
        if ENV_FILE_TOOLS.match(text) and not PRINTS_CONFIG.search(ENV_FILE.sub("", text)):
            text = ENV_FILE.sub("", text)
        hit = names_secret(text)
        if not hit or any(p.search(text.strip()) for p in SAFE) or copy_is_safe(text.strip()):
            continue
        if any(p.search(text.strip()) for p in PRINTS_NAME) or grep_pattern_only(raw):
            later = [t for _, t, _, _ in segments[n + 1:]] if sep == "|" else []
            if depth == 0 and not any(CONSUMES.search(t) for t in later):
                continue
        return hit, raw[:160]
    return None


def check(payload):
    tool, args = payload.get("tool_name", "Bash"), payload.get("tool_input") or {}
    if tool == "Bash":
        return check_command(args.get("command") or "")
    for key in ("file_path", "path", "glob"):
        value = str(args.get(key) or "")
        hit = names_secret(value.replace("\\", "/").rsplit("/", 1)[-1])
        if hit:
            return hit, value[:160]
    return None


def main():
    try:
        payload = json.load(sys.stdin)
        found = check(payload)
    except Exception:
        return 0
    if found:
        hit, seg = found
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": REASON.format(tool=payload.get("tool_name", "Bash"), hit=hit, seg=seg),
        }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
