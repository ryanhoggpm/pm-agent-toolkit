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

After a load, the rest of the command must not print what was loaded: no env
dump, no echo of a variable the command didn't set itself, no inline program that
prints the environment. An echo into a file, a login, sudo -S or ssh is fine. --env-file is fine for a program, not for an inline one.

It's a guardrail against accidents, not a wall. A script that opens the file, a
copy made earlier under another name, or a grep over a whole directory gets past
it. Fails open on a payload it can't parse, so it can't brick a session. If a
check itself fails, a call that names a secrets file is denied.
"""
import fnmatch
import json
import os
import posixpath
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
LEAD = re.compile(r"^(?:[({!]\s*|(?:then|do|else|if|while|time|command|builtin|exec|nohup)\s+"
                  r"|set\s+-a\s+|\w+=[^\s;]*\s+)+")
CONSUMES = re.compile(r"\b(?:xargs|parallel|read|eval|source|(?:ba|z|da|k)?sh|python3?|perl|ruby|node)\b")
TRACE = re.compile(r"^set\s+-\w*[xv]|^set\s+-o\s+(?:xtrace|verbose)|^(?:ba|z|da|k)?sh\s+-\w*[xv]")
DUMP = re.compile(r"^(?:[\w./]*/)?(?:env(?:\s+-\S+|\s+\w+=\S*)*|printenv\b[^>]*|export(?:\s+-p)?"
                  r"|(?:declare|typeset)(?:\s+-\w+(?:\s+\w+)*)?|set)\s*(?:>.*)?$")
ECHO = re.compile(r"^(?:echo|printf)\b")
# The environment, as a shell path or an inline program would reach it.
ENVIRON = r"(?:environ(?!ment)|process\.env|getenv|\bENV\b|\bENVIRON\b)"
PROC_ENVIRON = re.compile(r"/proc/\S*environ")
PRINTS_ENVIRON = re.compile(rf"(?:\b(?:print|printf|puts|say|console\.\w+|write|pprint|dumps)\b[^;\n]*{ENVIRON}"
                            rf"|\bnode\s[^;|\n]*-(?:p|pe|-print)\b[^;\n]*{ENVIRON})")
EXPANSION = re.compile(r"\$(?:\{([#!]?)(\w+)([^}]*)\}?|([A-Za-z_]\w*))")
SHELL_VARS = {"HOME", "PWD", "OLDPWD", "USER", "LOGNAME", "HOSTNAME", "SHELL", "PATH", "TMPDIR", "SECONDS",
              "RANDOM", "LINENO", "PIPESTATUS", "BASHPID", "EUID", "UID"}
# Programs that read a credential from stdin and don't print it.
TAKES_STDIN_SECRET = re.compile(
    r"^(?:(?:docker|podman|nerdctl|helm(?:\s+registry)?|oras|crane\s+auth)\s+login\b[^#]*\s--password-stdin"
    r"|(?:gh|glab)\s+auth\s+login\b[^#]*\s--(?:with-token|stdin)|gh\s+secret\s+set\s+\w+)(?=\s|$)")
STDIN_PREFIX = re.compile(r"^(?:(?:timeout(?:\s+-\S+)*\s+[\d.]+[smhd]?|nice|stdbuf(?:\s+-\S+)+|sshpass\s+-e)\s+)+")
SHELL = re.compile(r"(?:ba|z|da|k)?sh")
# Print their stdin whatever the arguments, and only when they get no file.
STDIN_PRINTERS = re.compile(r"tee|tr|sed|g?awk|jq|[ef]?grep|base64|xxd|od|hexdump|cut|rev|xargs|echo|printf")
FILE_PRINTERS = re.compile(r"cat|tac|nl|head|tail|less|more|sort|uniq|fold|strings|paste|column|diff|comm|join|bat")
READS_FILE = re.compile(rf"^(?:sudo\s+(?:-\S+\s+)*)?(?:(?:{STDIN_PRINTERS.pattern}|{FILE_PRINTERS.pattern})\s|done\b|<)")
# General-purpose interpreters: a value in their heredoc can be printed in too many ways to spot.
INTERPRETER = re.compile(r"(?:ba|z|da|k)?sh|python[\d.]*|node|bun|deno|ruby|perl|php|lua")
# A short option that takes the next word. In -uroot the value is already attached.
SUDO_VALUE = re.compile(r"-[ABbEeHiKklNnPSsVv]*[CDghpRrTtUu]|--(?:user|group|prompt|host|chdir|chroot|role|type|close-from|command-timeout)")
TO_FILE = re.compile(r"(?<!<)(?:&|\b\d)?>{1,2}\|?\s*[^\s<>&|;()]+")
LITERAL_PATH = re.compile(r"^(?:export\s+)?(\w+)=([\"']?)[~.]?/[\w./~ -]*\2$")
# Any device but /dev/null. Next to a loaded value, a write may really go to the terminal.
DEVICE = re.compile(r"/dev\b(?!/null\b)|/proc\b|\b(?:cd|pushd)\s+(?:dev|proc)\b")
PRINT_WORD = re.compile(r"\b(?:print|printf|echo|puts|say|write|console\.\w+|cat)\b")
TEXT = r"(?:\"(?:\\.|[^\"\\])*\"|'[^']*'|\\.|[^\s\"'\\])*"
ASSIGN = re.compile(rf"^(?:[({{]\s*|do\s+)*(?:(?:export|local|readonly)\s+)?(\w+)=({TEXT}|.*)$", re.S)
FOR = re.compile(r"^(?:[({]\s*|do\s+)*for\s+(\w+)\s+in\b(.*)$", re.S)
READ = re.compile(r"^(?:[({]\s*|do\s+|while\s+|IFS=\S*\s+)*read((?:\s+-[a-zA-Z]+)*)((?:\s+\w+)+)$")
# Commands that repeat their arguments, so $( ) around one is still the value.
REPEATS = re.compile(r"^(?:echo|printf|cat|tee|base64|tr|sed|awk|cut|rev|jq|xxd|od)\b")
ENV_FILE = re.compile(rf"\s--env-file(?:=|\s+){P}")
ENV_FILE_TOOLS = re.compile(r"^(?:docker|podman|docker-compose|node|bun|deno|uv|npx)\b")
PRINTS_CONFIG = re.compile(r"\s(?:\S*/)?(?:env|printenv|config|convert|set|eval)(?:\s|$)")
# An inline program, or an interpreter left reading one from stdin.
INLINE_FLAG = re.compile(r"\s(?:-\w*c|-pe|--eval|--print)(?:[\s=]|$)")
BARE_INTERPRETER = re.compile(r"(?:^|[\s/])(?:(?:ba|z|da|k)?sh|python[\d.]*|node|bun|deno|ruby|perl|php|-)\s*$")
WRITES_TO = re.compile(rf"(?<![<&\d])\d?>>?\s*({P})")
INTERPRETS = re.compile(r"(?:\b(?:ba|z|da|k)?sh\s+(?:-\S+\s+)*-\w*c\b|\beval\b|/dev/stdin|\bpython3?\s+-c\b"
                        r"|\|\s*(?:\S*/)?(?:(?:ba|z|da|k)?sh|xargs)\b)")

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


def mark_quoted_braces(s):
    """Turn a quoted { into \\x01. It's text to the shell, such as JSON, and can be too big to expand."""
    out, quote, i = [], "", 0
    while i < len(s):
        c = s[i]
        if c == "\\" and quote != "'":
            out.append(s[i:i + 2])
            i += 2
            continue
        if c in "\"'" and quote in ("", c):
            quote = "" if quote else c
        out.append("\x01" if c == "{" and quote and s[i - 1:i] != "$" else c)
        i += 1
    return s if quote else "".join(out)


def unquote(s):
    """What the shell sees after quote and backslash removal: .e"n"v -> .env"""
    if not INTERPRETS.search(s):
        s = mark_quoted_braces(s)
    return re.sub(r"\\(.)", r"\1", s.replace('"', "").replace("'", ""), flags=re.S)


def brace_expand(word, limit=512):
    """Comma brace expansion, enough to see {.,}env -> .env env. None if it's too big to check."""
    if len(word) > 4096 or len(re.findall(r"\{[^{}]*,", word)) > 16:
        return None
    todo, out = [word], []
    while todo:
        w = todo.pop()
        m = re.search(r"\{([^{}]*,[^{}]*)\}", w)
        if not m:
            out.append(w)
        else:
            todo += [w[:m.start()] + part + w[m.end():] for part in m.group(1).split(",")]
        if len(todo) + len(out) > limit:
            return None
    return out


def names_secret(text):
    """The secrets file a piece of shell text names, directly or by expansion."""
    m = SECRET.search(text)
    if m:
        return m.group(0)
    for word in re.split(r"[\s;&|()<>`]+", text):
        words = brace_expand(word) if "{" in word else [word]
        if words is None:
            return word[:60]
        if "\x01" in word:  # in case the quoting was misread
            words = words + (brace_expand(word.replace("\x01", "{")) or [])
        for w in words:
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


def env_file_is_safe(text):
    """--env-file hands values to a program. Not safe if that program is inline or prints them."""
    rest = ENV_FILE.sub("", text)
    if PRINTS_CONFIG.search(rest) or INLINE_FLAG.search(rest) or BARE_INTERPRETER.search(rest) \
            or "<" in rest or re.search(ENVIRON, rest):
        return False
    # docker uses -e and -p for a variable and a port; elsewhere they run a program.
    for flag, value in re.findall(r"\s-(e|p)(?:\s+(\S+)|$)", rest):
        plain = r"[A-Z_][A-Z0-9_]*(?:=[\w./:@,+-]*)?" if flag == "e" else r"[\d.:-]+(?:/(?:tcp|udp))?"
        if not re.match(r"(?:docker|podman)", text) or not re.fullmatch(plain, value):
            return False
    return True


def drop_single_quoted(raw):
    """Remove '...' text and \\$, which the shell doesn't expand. Keeps it all when quoting is unclear."""
    out, double, i = [], False, 0
    while i < len(raw):
        c = raw[i]
        if c == "\\":
            i += 2
            continue
        if c == "'" and not double:
            end = raw.find("'", i + 1)
            if end < 0:
                return raw
            i = end + 1
            continue
        double ^= c == '"'
        out.append(c)
        i += 1
    return raw if double else "".join(out)


def expands_loaded(raw, own):
    """True when shell text expands a variable that may have come from the file."""
    for op, braced, rest, bare in EXPANSION.findall(raw):
        name = braced or bare
        if op == "#" or rest.startswith(("+", ":+")):  # a length, or a word when set
            continue
        if op == "!" or not (name.isdigit() or name in SHELL_VARS or name in own):
            return True
    return False


def outside_quotes(raw):
    """raw with quotes removed, quoted operators masked and comments dropped. "" if quoting is unclear."""
    out, i = [], 0
    while i < len(raw):
        m = re.compile(r"""'([^']*)'|"((?:\\.|[^"\\])*)"|\\(.)""", re.S).match(raw, i)
        if m:
            out.append(re.sub(r"[<>|&;#\s]", "_", next(g for g in m.groups() if g is not None)))
            i = m.end()
        elif raw[i] in "'\"":
            return ""
        elif raw[i] == "#" and (not i or raw[i - 1].isspace()):
            i = raw.find("\n", i) if "\n" in raw[i:] else len(raw)
        else:
            out.append(raw[i])
            i += 1
    return "".join(out)


def writes_to(raw):
    """The files stdout goes to, when it goes only to files. Otherwise an empty list."""
    bare = outside_quotes(raw)
    if re.search(r"(?<!2)>&\s*\d", bare):
        return []
    paths = re.findall(r"(?:(?<![<>&\d])|(?<=&)|(?<=\b1))>{1,2}\|?\s*([^\s<>&|;()]+)", bare)
    # Normalize first: //dev/stderr and /tmp/../dev/stderr are still the terminal.
    real = ["/" + posixpath.normpath(p).lstrip("/") if p.startswith("/") else p for p in paths]
    if any(re.match(r"/(?:dev(?!/null$)|proc)(?:/|$)", r) or ("../" in r and re.search(r"/(?:dev|proc)/", r)) for r in real):
        return []
    return paths


def repeats_stdin(words):
    """True when a command would print what it reads from stdin, or run it."""
    words = TO_FILE.sub(" ", " ".join(words)).split()
    while words and (re.fullmatch(r"\w+=.*", words[0]) or words[0] in ("command", "exec", "nohup")):
        words = words[1:]
    if not words:
        return True
    name = words[0].rsplit("/", 1)[-1]
    if name == "sudo":  # its options can take values, so look at every word
        return any(STDIN_PRINTERS.fullmatch(w) or FILE_PRINTERS.fullmatch(w) for w in words[1:])
    if STDIN_PRINTERS.fullmatch(name):
        return True
    files = [w for w in words[1:] if not re.match(r"-.|\d+$|\d?[<>]", w)]
    return bool(FILE_PRINTERS.fullmatch(name)) and (not files or "-" in files)


def takes_stdin_quietly(raw):
    """True for a command known to consume a secret on stdin: a login, sudo -S, or ssh running one."""
    text = STDIN_PREFIX.sub("", LEAD.sub("", raw.strip()))
    if TAKES_STDIN_SECRET.match(unquote(text)):
        return True
    try:
        words = shlex.split(text, comments=True)
    except ValueError:
        return False
    if words[:1] == ["sudo"]:
        i, reads = 1, False
        while i < len(words) and words[i].startswith("-"):
            reads = reads or bool(re.fullmatch(r"-[ABbEeHiKklNnPsVv]*S[a-zA-Z]*|--stdin", words[i]))
            i += 2 if SUDO_VALUE.fullmatch(words[i]) else 1
        if not reads:
            return False
        rest = words[i:]
        return not rest or bool(SHELL.fullmatch(rest[0].rsplit("/", 1)[-1])) or not repeats_stdin(rest)
    if words[:1] != ["ssh"]:
        return False
    i = 1
    while i < len(words) and words[i].startswith("-"):
        i += 2 if re.fullmatch(r"-[a-zA-Z]*[bcDEFIiJLlmOopQRSWw]", words[i]) else 1
    # What the remote shell runs first is what reads stdin.
    remote = re.sub(r"^\s*(?:(?:cd\s+[^\s;&|]+|set\s+-\w+|umask\s+\d+)\s*(?:&&|;|\n)\s*)+", "", " ".join(words[i + 1:]))
    first = split_shell(remote)
    if not remote.strip() or not first:
        return False
    if READ.match(first[0][0].strip()):
        return not re.search(r"\b(?:echo|cat)\b[^;|\n]*\$", remote)
    if re.match(r"\s*(?:sudo|docker|podman)\b", remote):
        return takes_stdin_quietly(first[0][0])
    if writes_to(first[0][0]):
        return True
    try:
        head = shlex.split(first[0][0])
    except ValueError:
        return False
    return bool(head) and not SHELL.fullmatch(head[0].rsplit("/", 1)[-1]) and not repeats_stdin(head)


def output_is_kept(segments, n):
    """The files segment n prints to, [] for a quiet reader, None when it reaches the conversation."""
    raw, _, _, sep = segments[n]
    if sep == "|":
        return [] if takes_stdin_quietly(segments[n + 1][0]) else None
    if writes_to(raw):
        return writes_to(raw)
    level = 0  # inside { ...; } the closing brace decides
    for j in range(n + 1, len(segments)):
        text = segments[j][0]
        if text.startswith("}"):
            if level == 0:
                if segments[j][3] == "|":
                    return [] if takes_stdin_quietly(segments[j + 1][0]) else None
                return writes_to(text) or None
            level -= 1
        elif re.match(r"(?:(?:then|do|else)\s+)?\{\s", text):
            level += 1
    return None


def shows_file(text, written):
    """True when a command prints one of the files just written, under any path or glob for it."""
    if not written or not READS_FILE.match(STDIN_PREFIX.sub("", text)):
        return False
    text = TO_FILE.sub(" ", text)  # where it writes isn't something it reads
    names = {p.rsplit("/", 1)[-1] for p in written}
    return any(fnmatch.fnmatch(n, w.rsplit("/", 1)[-1]) for w in re.split(r"[\s<>]+", text) if w for n in names)


def heredoc_prints(command, own, written):
    """A heredoc or here-string that prints a loaded value, else None. Adds the files one is saved to."""
    for m in re.finditer(r"((?:[^\n;&|]|>&|&>)*)<<-?\s*(\w+)([^\n]*)\n(.*?\n)??[ \t]*\2(?=\s|\)|$)", command, re.S):
        body = m.group(4) or ""
        if not expands_loaded(body, own):
            continue
        reader = re.split(r"\$\(|\)|`", m.group(1))[-1]
        rest, _, piped = m.group(3).partition("|")
        written.update(writes_to(reader + rest))
        if writes_to(reader + rest) or takes_stdin_quietly(reader) or (piped and takes_stdin_quietly(piped)):
            continue
        try:
            words = shlex.split(STDIN_PREFIX.sub("", LEAD.sub("", reader.strip())))
        except ValueError:
            return m.group(0)
        # Other programs, such as psql, read it as data unless a line prints it.
        if repeats_stdin(words) or words[0] == "read" or any(INTERPRETER.fullmatch(w.rsplit("/", 1)[-1]) for w in words) \
                or any(PRINT_WORD.search(line) and expands_loaded(line, own) for line in body.splitlines()):
            return m.group(0)
    for m in re.finditer(r"((?:[^\n;&|]|>&|&>)*)<<<([^;&|\n]*)", command):
        if expands_loaded(drop_single_quoted(m.group(2)), ()) and not takes_stdin_quietly(m.group(1)) \
                and not (writes_to(m.group(0).replace("<<<", " ")) and not re.search(r"\bread\b", m.group(1))):
            return m.group(0)
    return None


def prints_after_load(command, segments):
    """The part of a command that prints what an earlier part loaded, else None."""
    first = next(i for i, (_, text, _, _) in enumerate(segments) if LOADS.match(text) and names_secret(text))
    flat = unquote(command)
    if re.search(r"(?:^|[;&|\s])set\s+-(?!a\b)\w*[xv]", flat) or any(TRACE.match(s[1]) for s in segments):
        return "shell tracing"
    m = PROC_ENVIRON.search(flat) or PRINTS_ENVIRON.search(flat)
    if m:
        return m.group(0)
    # Variables set before the first heredoc, and folder paths set before the load.
    before = {m.group(1) for s in segments[:first] if (m := LITERAL_PATH.match(s[0]))}
    for n, (raw, _, _, _) in enumerate(segments[first + 1:], first + 1):
        if "<<" in raw:
            break
        track_variables(segments, n, before)
    written = set()  # files that now hold a loaded value
    here = heredoc_prints(command, before, written)
    if here or (written and DEVICE.search(flat)):
        return here or "a loaded value written to a device"
    own = set()  # variables set since the load, from something other than a loaded value
    echoing = set()  # depths where an echo is still collecting its arguments
    for n, (raw, text, depth, sep) in enumerate(segments[first + 1:], first + 1):
        if DUMP.match(text) or shows_file(text, written):
            return raw
        echo = bool(ECHO.match(text)) or depth in echoing
        # Inside $( ) an echo is captured, so it prints only if an outer echo does.
        if echo and (depth == 0 or any(d < depth for d in echoing)) \
                and expands_loaded(drop_single_quoted(raw), own):
            files = output_is_kept(segments, n)
            if files is None or DEVICE.search(flat):
                return raw
            written.update(files)
        (echoing.add if echo and sep in ("$(", "`") else echoing.discard)(depth)
        track_variables(segments, n, own)
    return None


def track_variables(segments, n, own):
    """Update own for the assignment, for or read that segment n makes, if any."""
    raw, _, depth, sep = segments[n]
    k = n
    read = READ.match(raw)
    if read:
        own.update(read.group(2).split())
        return
    m = ASSIGN.match(raw) or FOR.match(raw)
    if not m:
        conditional = re.match(r"^(?:then|else|elif)\s+(?:(?:export|local|readonly)\s+)?(\w+)=", raw)
        if conditional:
            own.discard(conditional.group(1))
        return
    name, value = m.groups()
    opens = sep in ("$(", "`")
    # NAME=x cmd sets it for cmd only.
    clean = bool(FOR.match(raw) or opens or re.fullmatch(TEXT, value, re.S))
    clean = clean and not expands_loaded(drop_single_quoted(value), own)
    while clean and opens:  # follow $( ) to the end of the value
        n += 1
        while n < len(segments) and segments[n][2] > depth:
            inner, text = segments[n][:2]
            if REPEATS.match(text) and expands_loaded(drop_single_quoted(inner), own):
                clean = False
            n += 1
        if n < len(segments):
            clean = clean and not expands_loaded(segments[n][0], own)
            opens = segments[n][3] in ("$(", "`")
        else:
            opens = False
    # [ -z "$X" ] && X=default, or ... || X=default, may leave the loaded value in place.
    while k and segments[k - 1][3] in ("&&", "||"):
        k -= 1
        if segments[k][3] == "||" or re.match(r"(?:\[|test\b)", segments[k][1]):
            clean = clean and name in own
            break
    (own.add if clean else own.discard)(name)


def check_command(command):
    """(hit, segment) for the first part that would print a secrets file, else None."""
    full = decode_ansi_c(command)
    command = drop_heredoc_text(full)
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
        printed = prints_after_load(full, segments)
        if printed:
            return "a loaded secrets file", printed.strip()[:160]

    for n, (raw, text, depth, sep) in enumerate(segments):
        # Writing to the file doesn't print it. `<>` opens for reading too.
        text = WRITES_TO.sub(lambda m: " " if not re.match(r"/(?:dev|proc)/", m.group(1)) else m.group(0), text)
        if ENV_FILE_TOOLS.match(text) and env_file_is_safe(text):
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
        tool_input = json.dumps(payload["tool_input"])
    except Exception:
        return 0  # not a payload this hook understands
    try:
        found = check(payload)
    except Exception:
        m = SECRET.search(tool_input)
        found = (m.group(0), "the check failed on this call") if m else None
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
