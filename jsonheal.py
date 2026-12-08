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

def _fix_plain(segment):
    """Rewrites applied only to text OUTSIDE string literals."""
    segment = re.sub(r"\bNone\b", "null", segment)
    segment = re.sub(r"\bTrue\b", "true", segment)
    segment = re.sub(r"\bFalse\b", "false", segment)
    # unquoted keys
    segment = re.sub(r"([\{,]\s*)([A-Za-z_][\w\-]*)(\s*:)", r'\1"\2"\3', segment)
    return segment

def _normalize(s):
    """String-aware pass: strip comments, convert single-quoted strings and
    fix Python literals, all without touching the inside of string values."""
    s = (s.replace("\u201c", '"').replace("\u201d", '"')
          .replace("\u2018", "'").replace("\u2019", "'"))
    out, plain = [], []
    i, n = 0, len(s)

    def flush_plain():
        if plain:
            out.append(_fix_plain("".join(plain)))
            plain.clear()

    while i < n:
        ch = s[i]
        if ch == '/' and i + 1 < n and s[i + 1] == '/':
            j = s.find('\n', i)
            i = n if j == -1 else j
        elif ch == '/' and i + 1 < n and s[i + 1] == '*':
            j = s.find('*/', i + 2)
            i = n if j == -1 else j + 2
        elif ch == '"':
            flush_plain()
            j = i + 1
            while j < n:
                if s[j] == '\\':
                    j += 2
                    continue
                if s[j] == '"':
                    break
                j += 1
            out.append(s[i:min(j + 1, n)])
            i = j + 1
        elif ch == "'":
            flush_plain()
            # a ' closes the string only when followed by a JSON delimiter;
            # otherwise it is an apostrophe inside the value
            j = i + 1
            while j < n:
                if s[j] == '\\':
                    j += 2
                    continue
                if s[j] == "'":
                    k = j + 1
                    while k < n and s[k] in ' \t\r\n':
                        k += 1
                    if k >= n or s[k] in ':,}]':
                        break
                j += 1
            inner = s[i + 1:j].replace('\\\'', '\'')
            out.append(json.dumps(inner))
            i = j + 1
        else:
            plain.append(ch)
            i += 1
    flush_plain()
    return "".join(out)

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
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    try:
        return json.loads(text)
    except Exception:
        pass
    s = _extract(_strip_fences(text)).strip()
    s = _normalize(s)
    s = _close_open(s)
    s = re.sub(r",\s*([\}\]])", r"\1", s)  # trailing commas
    try:
        return json.loads(s)
    except Exception:
        pass
    # tolerate chatter after a complete JSON value: parse just the first value
    try:
        obj, _ = json.JSONDecoder().raw_decode(s.lstrip())
        return obj
    except Exception as e:
        raise ValueError(f"could not repair JSON: {e}")

def _decode(data, source):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{source} is not valid UTF-8 (byte {exc.start}); convert it to UTF-8 first")

def read_input(path):
    """Read the input as text, or raise ValueError with a message safe to print."""
    if path is None:
        stream = getattr(sys.stdin, "buffer", None)
        if stream is None:          # already a text stream (tests, some runners)
            return sys.stdin.read()
        return _decode(stream.read(), "stdin")
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except FileNotFoundError:
        raise ValueError(f"no such file: {path}")
    except IsADirectoryError:
        raise ValueError(f"is a directory: {path}")
    except PermissionError:
        raise ValueError(f"permission denied: {path}")
    except OSError as exc:
        raise ValueError(f"could not read {path}: {exc.strerror or exc}")
    return _decode(data, path)

def main(argv=None):
    p = argparse.ArgumentParser(prog="jsonheal")
    p.add_argument("file", nargs="?")
    a = p.parse_args(argv)
    try:
        text = read_input(a.file)
    except ValueError as exc:
        print(f"jsonheal: {exc}", file=sys.stderr)
        return 2
    try:
        healed = heal(text)
    except ValueError as exc:
        print(f"jsonheal: {exc}", file=sys.stderr)
        return 1
    try:
        out = json.dumps(healed, indent=2, ensure_ascii=False)
    except RecursionError:
        # a pathologically nested document can parse but not be re-serialized
        print("jsonheal: the repaired data is nested too deeply to print", file=sys.stderr)
        return 1
    try:
        print(out)
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except BrokenPipeError:
            pass
    return 0

if __name__ == "__main__":
    sys.exit(main())
