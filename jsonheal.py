"""Repair the broken JSON that LLMs love to return."""
import json, re, sys, argparse

def _strip_fences(s):
    m = re.search(r"```(?:json)?\s*(.*?)```", s, re.S)
    if m:
        return m.group(1)
    return s

def _extract(s):
    starts = [i for i in (s.find("{"), s.find("[")) if i != -1]
    return s[min(starts):] if starts else s

def _fix_quotes_and_comments(s):
    s = re.sub(r"//[^\n]*", "", s) if not re.search(r"https?://", s) else s
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u2018", "'").replace("\u2019", "'")
    # single-quoted strings -> double quoted (simple cases)
    s = re.sub(r"(?<![\w\"])'([^'\n]*)'(?=\s*[:,\}\]])", lambda m: json.dumps(m.group(1)), s)
    # unquoted keys
    s = re.sub(r"([\{,]\s*)([A-Za-z_][\w\-]*)(\s*:)", r'\1"\2"\3', s)
    s = re.sub(r"\bNone\b", "null", s)
    s = re.sub(r"\bTrue\b", "true", s)
    s = re.sub(r"\bFalse\b", "false", s)
    return s

def _close_open(s):
    stack, in_str, esc = [], False, False
    for ch in s:
        if in_str:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': in_str = False
        else:
            if ch == '"': in_str = True
            elif ch in "{[": stack.append("}" if ch == "{" else "]")
            elif ch in "}]" and stack: stack.pop()
    if in_str:
        s += '"'
    s = re.sub(r",\s*$", "", s)
    s = re.sub(r':\s*$', ': null', s)
    return s + "".join(reversed(stack))

def heal(text: str):
    """Return parsed Python data from messy JSON text. Raises ValueError if hopeless."""
    try:
        return json.loads(text)
    except Exception:
        pass
    s = _extract(_strip_fences(text)).strip()
    s = _fix_quotes_and_comments(s)
    s = _close_open(s)
    s = re.sub(r",\s*([\}\]])", r"\1", s)  # trailing commas
    try:
        return json.loads(s)
    except Exception as e:
        raise ValueError(f"could not repair JSON: {e}")

def main(argv=None):
    p = argparse.ArgumentParser(prog="jsonheal")
    p.add_argument("file", nargs="?")
    a = p.parse_args(argv)
    text = open(a.file, encoding="utf-8").read() if a.file else sys.stdin.read()
    try:
        print(json.dumps(heal(text), indent=2, ensure_ascii=False))
    except ValueError as e:
        print(e, file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
