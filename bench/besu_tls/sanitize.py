"""Remove TLS session secrets from openssl s_client outputs, in place.

Usage: python3 -I sanitize.py FILE...

s_client prints the session's master key, session ID, resumption PSK and
session ticket. They belong to a throwaway test session, but are not needed
to read the result, so they are removed before anything is published. The
lines the classifier reads (protocol, cipher, negotiated group, temp key,
alerts) are kept. Prints how many lines were changed in each file.
"""
import re
import sys

SECRET = re.compile(r"^(\s*(?:Master-Key|Session-ID|Session-ID-ctx|Resumption PSK|PSK identity|PSK identity hint):)(.*)$")
TICKET = re.compile(r"^\s*TLS session ticket:\s*$")
HEXDUMP = re.compile(r"^\s*[0-9a-f]{4} - ")


def sanitize(text):
    out, changed, in_ticket = [], 0, False
    for line in text.split("\n"):
        if in_ticket:
            if HEXDUMP.match(line):
                changed += 1
                continue
            in_ticket = False
        m = SECRET.match(line)
        if m and m.group(2).strip() not in ("", "None"):
            line = m.group(1) + " [removed]"
            changed += 1
        elif TICKET.match(line):
            line = line.rstrip() + " [removed]"
            in_ticket = True
            changed += 1
        out.append(line)
    return "\n".join(out), changed


def main(paths):
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text, n = sanitize(fh.read())
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"{path}: {n} lines sanitized")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
