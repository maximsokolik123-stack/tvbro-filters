#!/usr/bin/env python3
# Combines the uBO default-enabled filter lists into one combined.txt
import datetime, sys, urllib.parse, urllib.request

LISTS = [
    ("uBlock filters - Ads",           "https://ublockorigin.github.io/uAssets/filters/filters.txt"),
    ("uBlock filters - Badware risks", "https://ublockorigin.github.io/uAssets/filters/badware.txt"),
    ("uBlock filters - Privacy",       "https://ublockorigin.github.io/uAssets/filters/privacy.txt"),
    ("uBlock filters - Quick fixes",   "https://ublockorigin.github.io/uAssets/filters/quick-fixes.txt"),
    ("uBlock filters - Unbreak",       "https://ublockorigin.github.io/uAssets/filters/unbreak.txt"),
    ("EasyList",                       "https://easylist.to/easylist/easylist.txt"),
    ("AdGuard - Mobile Ads",           "https://filters.adtidy.org/extension/ublock/filters/11.txt"),
    ("EasyPrivacy",                    "https://easylist.to/easylist/easyprivacy.txt"),
    ("Online Malicious URL Blocklist", "https://malware-filter.gitlab.io/urlhaus-filter/urlhaus-filter-agh-online.txt"),
    ("Peter Lowe's list",              "https://pgl.yoyo.org/adservers/serverlist.php?hostformat=adblockplus&showintro=0&mimetype=plaintext"),
]

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (list-merger)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode("utf-8", "replace")

def load(url, depth=0):
    """Fetch a list, inlining !#include files (resolved relative to the list's URL)."""
    if depth > 5:
        raise RuntimeError("Too many nested includes: " + url)
    lines = []
    for line in fetch(url).splitlines():
        s = line.strip()
        if s.startswith("!#include "):
            lines += load(urllib.parse.urljoin(url, s.split(None, 1)[1]), depth + 1)
        else:
            lines.append(line)
    return lines

def main():
    out, seen, cond = [], set(), []
    for name, url in LISTS:
        n = 0
        out.append("! ---------- " + name + " ----------")
        for line in load(url):
            s = line.strip()
            if not s or s.startswith("["):          # blank lines / [Adblock Plus ...] headers
                continue
            if s.startswith("!#if"):
                cond.append(s); out.append(s); continue
            if s.startswith("!#else"):
                if cond: cond[-1] = s
                out.append(s); continue
            if s.startswith("!#endif"):
                if cond: cond.pop()
                out.append(s); continue
            if s.startswith("!"):                   # keep !# directives, drop plain comments
                if s.startswith("!#"): out.append(s)
                continue
            key = (tuple(cond), s)                  # dedupe only within the same !#if context
            if key in seen: continue
            seen.add(key); out.append(s); n += 1
        print(f"{name}: {n} filters", file=sys.stderr)
    now = datetime.datetime.now(datetime.timezone.utc)
    header = [
        "[Adblock Plus 2.0]",
        "! Title: TV Bro combined (uBO default lists)",
        "! Last modified: " + now.strftime("%a, %d %b %Y %H:%M:%S UTC"),
        "! Expires: 1 day",
        "! Homepage: https://github.com/YOUR_USERNAME/tvbro-filters",
    ]
    with open("combined.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(header + out) + "\n")

if __name__ == "__main__":
    main()
