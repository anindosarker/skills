#!/usr/bin/env python3
"""Copy a settings file and replace every secret value by REDACTED.

Usage: redact.py <source> <copy>      (.json or .toml)

Redacted:
  - every value under env, environment, headers and similar tables
    (0, 1, true and false stay)
  - every value of a key with a name like token, secret, password or api_key
  - credentials inside other strings: Authorization headers, --token flags,
    user:password in URLs, webhook URLs, known token formats
A plain reference such as $TOKEN or ${TOKEN} stays: it is a name, not a value.

The copy is written only when the whole file was read and checked. On any
doubt the script stops with exit code 1 and leaves the old copy as it was.
It never prints a value.
"""

import base64
import json
import os
import re
import sys

try:
    import tomllib  # Python 3.11 and newer: used as a second check
except ImportError:
    tomllib = None

R = "REDACTED"

NAME = (
    r"(?:token|secret|passw(?:or)?d|passphrase|pwd|api[_-]?key|credential|private[_-]?key"
    r"|access[_-]?key|auth(?!or(?!iz))|bearer|cookie|webhook|dsn)"
)
NAME_RE = re.compile(NAME, re.I)
# A number under a key like max_output_tokens is a limit, not a secret.
LIMIT_RE = re.compile(r"max|limit|count|budget|window", re.I)
VALUE_TABLES = {"env", "environment", "headers", "http_headers", "env_http_headers"}
HARMLESS = {"", "0", "1", "true", "false", R}

# One shell word: $(...), ${...}, `...`, a quoted text or a plain word.
WORD = r"""\$\([^)]*\)|\$\{[^}]*\}|`[^`]*`|"[^"]*"|'[^']*'|[^\s"'&;|,)}]+"""
REFERENCE = re.compile(r"\$\(\S[^)]*\)|\$\{\w+(?::?[-+?=])?\}|\$\w+|`[^`]*`")
SCHEME = re.compile(r"\b(?:bearer|basic|token|digest)\b", re.I)

FLAG_RE = re.compile(rf"--?[\w-]*{NAME}[\w-]*", re.I)
ENCODED = re.compile(r"(-(?:encodedcommand|enc|ec)\s+)([A-Za-z0-9+/=]{16,})", re.I)
HEADER = re.compile(r"""(authorization\\*["']?\s*[:=]\s*\\*["']?)([^"'\n\\]+)""", re.I)
ASSIGN = re.compile(rf"""([\w.-]*{NAME}[\w-]*\\*["']?\s*(?::-|:=|=|:)\s*\\*)({WORD})""", re.I)
FLAG = re.compile(rf"((?<![\w-])--?[\w-]*{NAME}[\w-]*\s+)({WORD})", re.I)
USER = re.compile(rf"((?:^|\s)(?:-u|--user)[\s=]+)({WORD})")
USERINFO = re.compile(r"(://)([^\s/@\"']+)(@)")
WHOLE = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S),
    re.compile(r"(?<=\bbearer )\s*[\w.~+/=-]{6,}", re.I),
    re.compile(r"(?<=\bbasic )\s*[\w+/=-]{16,}", re.I),
    re.compile(r"(?<=[?&]key=)[^&\s\"'$]+|(?<=[?&]sig=)[^&\s\"'$]+|(?<=[?&]signature=)[^&\s\"'$]+", re.I),
    re.compile(r"(?<=hooks\.slack\.com/)[^\s\"']+"),
    re.compile(r"(?<=/api/webhooks/)[^\s\"']+"),
    re.compile(r"\b(?:bot)?\d{8,10}:[\w-]{30,}"),
    re.compile(
        r"\b(?:sk-[\w-]{12,}|[srp]k_(?:live|test)_\w{8,}|gh[pousr]_\w{16,}|github_pat_\w{16,}"
        r"|glpat-[\w-]{12,}|xox[a-z]-[\w-]{8,}|xapp-[\w-]{8,}|A[KS]IA[0-9A-Z]{16}|AIza[\w-]{20,}"
        r"|ya29\.[\w-]+|npm_\w{20,}|pypi-[\w-]{20,}|hf_\w{16,}|ntn_\w{16,}|lin_api_\w{16,}"
        r"|dop_v1_\w{16,}|SG\.[\w-]{12,}(?:\.[\w-]+)?|eyJ[\w-]{8,}\.[\w-]+(?:\.[\w-]*)?)"
    ),
    # Any long run of letters and digits together looks like a key. A sha256: hash is not one.
    re.compile(r"(?<!sha256:)\b(?=[A-Za-z]*\d)(?=\d*[A-Za-z])[A-Za-z0-9]{32,}\b"),
]


class CannotRedact(Exception):
    pass


def only_references(text):
    """True when nothing but variable references, scheme words and signs is left."""
    rest = SCHEME.sub("", REFERENCE.sub("", text)).replace(R, "")
    return not re.search(r"\w", rest)


def _word(m):
    head, word = m.group(1), m.group(2)
    if only_references(word) or (word.startswith("-") and head[-1:].isspace()):
        return m.group(0)
    if word[0] in "\"'" and word[-1] == word[0] and len(word) > 1:
        tail = "\\" if word[-2] == "\\" else ""
        return head + word[0] + R + tail + word[0]
    return head + R


def _user(m):
    return _word(m) if ":" in m.group(2) else m.group(0)


def _userinfo(m):
    who = m.group(2)
    # git@ and other plain user names are not secret
    if only_references(who) or (":" not in who and len(who) < 16):
        return m.group(0)
    return m.group(1) + R + m.group(3)


def clean(text):
    """Redact the credentials inside one string."""
    kept = []

    def encoded(m):
        # PowerShell -EncodedCommand is base64 of a script, not a key: look inside.
        try:
            inner = base64.b64decode(m.group(2), validate=True).decode("utf-16-le")
        except ValueError:
            return m.group(1) + R
        if clean(inner) != inner:
            return m.group(1) + R
        kept.append(m.group(2))
        return f"{m.group(1)}\0{len(kept) - 1}\0"

    text = ENCODED.sub(encoded, text)
    text = HEADER.sub(lambda m: m.group(0) if only_references(m.group(2)) else m.group(1) + R, text)
    text = USERINFO.sub(_userinfo, text)
    for pattern in WHOLE:
        text = pattern.sub(R, text)
    text = ASSIGN.sub(_word, text)
    text = FLAG.sub(_word, text)
    text = USER.sub(_user, text)
    return re.sub("\0(\\d+)\0", lambda m: kept[int(m.group(1))], text)


def is_secret(path):
    """True when a key on the path holds secret values."""
    for i, key in enumerate(path):
        if key.startswith("/") and not key.startswith("//"):
            continue  # a folder like /home/ann/auth-app, as in the projects table of Codex
        if key.lower() in VALUE_TABLES or NAME_RE.search(key):
            return True
        if key == "set" and i and path[i - 1] == "shell_environment_policy":
            return True
    return False


def leaf(value, path, before=None):
    """Redact one string or number. `before` is the item before it in a list."""
    if value is None or isinstance(value, bool):
        return value
    secret = is_secret(path)
    if not isinstance(value, str):
        if not secret or value in (0, 1) or (path and LIMIT_RE.search(path[-1])):
            return value
        return R
    if value in HARMLESS:
        return value
    if isinstance(before, str) and not value.startswith("-"):
        if FLAG_RE.fullmatch(before) or (before in ("-u", "--user") and ":" in value):
            secret = True
    if secret:
        return value if only_references(value) else R
    return clean(value)


def walk(node, path=(), before=None):
    if isinstance(node, dict):
        out = {clean(k): walk(v, path + (k,)) for k, v in node.items()}
        if len(out) != len(node):
            raise CannotRedact("two keys are the same after redaction")
        return out
    if isinstance(node, list):
        return [walk(v, path, node[i - 1] if i else None) for i, v in enumerate(node)]
    return leaf(node, path, before)


def redact_json(text):
    data = walk(json.loads(text))
    if walk(data) != data:
        raise CannotRedact("the result is not stable")
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


class Toml:
    """Reads TOML from start to end and copies it, with the values redacted.

    Python has no TOML writer, and before 3.11 no reader. Comments, order and
    layout stay. Anything the reader does not know stops the copy.
    """

    SPACE = re.compile(r"[ \t]*")
    BLANK = re.compile(r"[ \t\r\n]+")
    COMMENT = re.compile(r"#[^\n]*")
    BARE = re.compile(r"[A-Za-z0-9_-]+")
    SCALAR = re.compile(r"\d{4}-\d\d-\d\d \d\d:[^\s,\]}#]+|[^\s,\]}#\"'\[{=]+")
    STRINGS = [
        ('"""', re.compile(r'"""((?:[^\\"]|\\.|"{1,2}(?!"))*"{0,2})"""', re.S)),
        ("'''", re.compile(r"'''((?:[^']|'{1,2}(?!'))*'{0,2})'''", re.S)),
        ('"', re.compile(r'"((?:[^\\"\n]|\\.)*)"')),
        ("'", re.compile(r"'([^'\n]*)'")),
    ]
    ESCAPE = re.compile(r"\\(?:u([0-9a-fA-F]{4})|U([0-9a-fA-F]{8})|x([0-9a-fA-F]{2})|([ \t]*\r?\n\s*)|(.))", re.S)
    PLAIN = {"b": "\b", "t": "\t", "n": "\n", "f": "\f", "r": "\r", "e": "\x1b", '"': '"', "\\": "\\"}

    def __init__(self, text):
        self.text, self.pos, self.out = text, 0, []

    def stop(self):
        raise CannotRedact(f"line {self.text.count(chr(10), 0, self.pos) + 1} is not TOML this script can read")

    def peek(self, n=1):
        return self.text[self.pos : self.pos + n]

    def take(self, pattern):
        m = pattern.match(self.text, self.pos)
        if not m:
            self.stop()
        self.pos = m.end()
        return m

    def copy(self, pattern):
        self.out.append(self.take(pattern).group(0))

    def sign(self, sign):
        self.copy(self.SPACE)
        if self.peek(len(sign)) != sign:
            self.stop()
        self.pos += len(sign)
        self.out.append(sign)

    def blanks(self):
        """Copy white space, new lines and comments."""
        while True:
            if self.peek() == "#":
                self.out.append(clean(self.take(self.COMMENT).group(0)))
            elif self.BLANK.match(self.text, self.pos):
                self.copy(self.BLANK)
            else:
                return

    def end_of_line(self):
        self.copy(self.SPACE)
        if self.peek() == "#":
            self.out.append(clean(self.take(self.COMMENT).group(0)))
        if self.peek() not in ("", "\n", "\r"):
            self.stop()

    def decode(self, m):
        def one(e):
            code = e.group(1) or e.group(2) or e.group(3)
            if code:
                return chr(int(code, 16))
            if e.group(4) is not None:
                return ""
            if e.group(5) not in self.PLAIN:
                self.stop()
            return self.PLAIN[e.group(5)]

        return self.ESCAPE.sub(one, m)

    def string(self, change):
        for quote, pattern in self.STRINGS:
            if self.peek(len(quote)) == quote:
                m = self.take(pattern)
                value = m.group(1)
                if len(quote) == 3:
                    value = re.sub(r"\A\r?\n", "", value)
                if quote[0] == '"':
                    value = self.decode(value)
                new = change(value)
                self.out.append(m.group(0) if new == value else json.dumps(new, ensure_ascii=False))
                return value
        self.stop()

    def key(self):
        path = ()
        while True:
            self.copy(self.SPACE)
            if self.peek() in ('"', "'"):
                path += (self.string(clean),)
            else:
                m = self.take(self.BARE)
                self.out.append(clean(m.group(0)))
                path += (m.group(0),)
            self.copy(self.SPACE)
            if self.peek() != ".":
                return path
            self.sign(".")

    def pair(self, table):
        path = table + self.key()
        self.sign("=")
        self.copy(self.SPACE)
        self.value(path)

    def value(self, path, before=None):
        c = self.peek()
        if c in ('"', "'") and c:
            return self.string(lambda v: leaf(v, path, before))
        if c == "[":
            self.sign("[")
            last = None
            while True:
                self.blanks()
                if self.peek() == "]":
                    break
                last = self.value(path, last)
                self.blanks()
                if self.peek() != ",":
                    break
                self.sign(",")
            self.sign("]")
            return None
        if c == "{":
            self.sign("{")
            while True:
                self.blanks()
                if self.peek() == "}":
                    break
                self.pair(path)
                self.blanks()
                if self.peek() != ",":
                    break
                self.sign(",")
            self.sign("}")
            return None
        word = self.take(self.SCALAR).group(0)
        if word in ("true", "false"):
            self.out.append(word)
        else:
            number = int(word) if word in ("0", "1") else 2  # 2: any other number or date
            self.out.append(json.dumps(R) if leaf(number, path) == R else word)
        return None

    def run(self):
        table = ()
        while True:
            self.blanks()
            if self.pos >= len(self.text):
                return "".join(self.out)
            if self.peek() == "[":
                double = self.peek(2) == "[["
                self.sign("[[" if double else "[")
                table = self.key()
                self.sign("]]" if double else "]")
            else:
                self.pair(table)
            self.end_of_line()


def redact_toml(text):
    out = Toml(text).run()
    if Toml(out).run() != out:
        raise CannotRedact("the result is not stable")
    if tomllib and walk(tomllib.loads(text)) != tomllib.loads(out):
        raise CannotRedact("the second check found a difference")
    return out


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, copy = sys.argv[1:]
    name = os.path.basename(source)
    try:
        redact = {".json": redact_json, ".toml": redact_toml}[os.path.splitext(source)[1]]
        with open(source, encoding="utf-8") as f:
            text = redact(f.read())
        temp = copy + ".tmp"
        with open(temp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(temp, copy)
    except CannotRedact as e:
        sys.exit(f"{name}: {e}")
    except Exception as e:  # the message of an unknown error could hold a value
        sys.exit(f"{name}: {type(e).__name__}")


if __name__ == "__main__":
    main()
