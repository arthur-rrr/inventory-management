#!/usr/bin/env python3
"""Audit the CSS in a Vue/Vite app so a redesign can be measured.

Scans .vue files (their <style> blocks) and .css files under a source directory and reports
how consistent the styling is: distinct colors, radii, shadows, font sizes and z-indexes,
media queries, fixed/sticky pixel offsets, class selectors redeclared in several files, and
how much of the styling already goes through var(--token) references.

Usage:
  python -I audit_styles.py <src_dir> [--json out.json] [--baseline before.json]
                            [--top N] [--tokens-file path]

--baseline compares against an earlier --json run and exits 1 if the number of hard-coded
values outside the tokens file went up. Standard library only; read-only.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

STYLE_RE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.S | re.I)
COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
FUNC_COLOR_RE = re.compile(r"\b(?:rgba?|hsla?)\([^)]*\)", re.I)
RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}")
DECL_RE = re.compile(r"([a-zA-Z-]+)\s*:\s*([^;{}]+)")
MEDIA_RE = re.compile(r"@media\s*([^{]+)\{")
LENGTH_RE = re.compile(r"(?<![\w.#-])(?:0?\.\d+|[1-9]\d*(?:\.\d+)?)(?:px|rem|em)\b")
SIMPLE_CLASS_RE = re.compile(r"^\.[A-Za-z_][\w-]*$")

SPACING_PROPS = re.compile(r"^(?:padding|margin)(?:-(?:top|right|bottom|left))?$|^(?:row-|column-)?gap$")
TRACKED_PROPS = re.compile(
    r"^(?:color|background(?:-color)?|border(?:-(?:top|right|bottom|left))?(?:-color)?|outline(?:-color)?|"
    r"fill|stroke|box-shadow|font-size|z-index|border(?:-[a-z]+)?-radius)$"
)


def blank_comments(text):
    """Replace comments with spaces, keeping newlines so line numbers stay right."""
    return COMMENT_RE.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def style_chunks(path, text):
    """Yield (css, first_line) for each stylesheet chunk in a file."""
    if path.endswith(".vue"):
        for m in STYLE_RE.finditer(text):
            yield m.group(1), text.count("\n", 0, m.start(1)) + 1
    else:
        yield text, 1


def norm_hex(h):
    h = h.lower()
    if len(h) == 4:
        h = "#" + "".join(c * 2 for c in h[1:])
    return h


def rgb(h):
    h = norm_hex(h)
    if len(h) not in (7, 9):
        return None
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def near_groups(color_counts, threshold=40):
    """Greedy grouping of 6-digit hex colors that are visually close, most frequent first."""
    items = [(c, n) for c, n in color_counts.items() if rgb(c) and len(norm_hex(c)) == 7]
    items.sort(key=lambda x: -x[1])
    used, groups = set(), []
    for c, n in items:
        if c in used:
            continue
        members = [(c, n)]
        used.add(c)
        for d, m in items:
            if d in used:
                continue
            a, b = rgb(c), rgb(d)
            if sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5 <= threshold:
                members.append((d, m))
                used.add(d)
        if len(members) > 1:
            groups.append(members)
    return groups


def is_literal(prop, value):
    value = value.strip()
    if "var(" in value:
        return False
    if prop == "z-index":
        return bool(re.fullmatch(r"-?[1-9]\d*", value))
    return bool(HEX_RE.search(value) or FUNC_COLOR_RE.search(value) or LENGTH_RE.search(value))


def scan(src_dir, tokens_file):
    stats = {
        "colors": defaultdict(list), "radii": defaultdict(list), "shadows": defaultdict(list),
        "font_sizes": defaultdict(list), "z_indexes": defaultdict(list),
    }
    media, offsets = [], []
    selector_files = defaultdict(set)
    per_file_literals = Counter()
    var_count = literal_count = gradients = style_blocks = 0
    files = Counter()

    for root, dirs, names in os.walk(src_dir):
        dirs[:] = [d for d in dirs if d not in ("node_modules", "dist", ".git")]
        for name in names:
            if not name.endswith((".vue", ".css")):
                continue
            path = os.path.join(root, name)
            rel = os.path.relpath(path, src_dir).replace("\\", "/")
            is_tokens = tokens_file and os.path.abspath(path) == os.path.abspath(tokens_file)
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            files[os.path.splitext(name)[1]] += 1
            for css, base in style_chunks(path, text):
                style_blocks += 1
                if is_tokens:
                    continue
                css = blank_comments(css)
                for m in MEDIA_RE.finditer(css):
                    media.append({"file": rel, "line": base + css.count("\n", 0, m.start()),
                                  "condition": " ".join(m.group(1).split())})
                for m in RULE_RE.finditer(css):
                    selector, body = m.group(1), m.group(2)
                    line = base + css.count("\n", 0, m.start(1) + len(selector) - len(selector.lstrip()))
                    for sel in selector.split(","):
                        sel = sel.strip()
                        if SIMPLE_CLASS_RE.match(sel):
                            selector_files[sel].add(rel)
                    decls = [(p.lower(), v.strip()) for p, v in DECL_RE.findall(body)]
                    positioned = any(p == "position" and v in ("sticky", "fixed") for p, v in decls)
                    for prop, value in decls:
                        loc = f"{rel}:{line}"
                        if "gradient(" in value:
                            gradients += 1
                        for h in HEX_RE.findall(value):
                            stats["colors"][norm_hex(h)].append(loc)
                        for f in FUNC_COLOR_RE.findall(value):
                            stats["colors"][re.sub(r"\s+", "", f.lower())].append(loc)
                        # Only literals count as distinct values: var(--token) references are the goal state.
                        if "var(" in value:
                            pass
                        elif prop == "border-radius" or re.fullmatch(r"border-[a-z]+-[a-z]+-radius", prop):
                            stats["radii"][" ".join(value.split())].append(loc)
                        elif prop == "box-shadow" and value != "none":
                            stats["shadows"][" ".join(value.split())].append(loc)
                        elif prop == "font-size":
                            stats["font_sizes"][value].append(loc)
                        elif prop == "z-index":
                            stats["z_indexes"][value].append(loc)
                        if positioned and prop in ("top", "right", "bottom", "left") and LENGTH_RE.search(value) \
                                and "var(" not in value:
                            offsets.append({"file": rel, "line": line, "selector": selector.strip(),
                                            "property": prop, "value": value})
                        if TRACKED_PROPS.match(prop) or SPACING_PROPS.match(prop):
                            if "var(" in value:
                                var_count += 1
                            elif is_literal(prop, value):
                                literal_count += 1
                                per_file_literals[rel] += 1
    total = var_count + literal_count
    return {
        "files": dict(files), "style_blocks": style_blocks,
        "tokens_file": tokens_file,
        "distinct_colors": len(stats["colors"]), "distinct_radii": len(stats["radii"]),
        "distinct_shadows": len(stats["shadows"]), "distinct_font_sizes": len(stats["font_sizes"]),
        "distinct_z_indexes": len(stats["z_indexes"]), "gradients": gradients,
        "media_queries": len(media), "media": media, "fixed_offsets": offsets,
        "duplicated_selectors": {s: sorted(f) for s, f in selector_files.items() if len(f) > 1},
        "duplicated_selector_count": sum(1 for f in selector_files.values() if len(f) > 1),
        "literals_outside_tokens": literal_count, "var_declarations": var_count,
        "var_pct": round(100.0 * var_count / total, 1) if total else 0.0,
        "per_file_literals": dict(per_file_literals.most_common()),
        "top": {k: sorted(((v, len(locs), locs[:3]) for v, locs in d.items()), key=lambda x: -x[1])
                for k, d in stats.items()},
        "near_duplicate_colors": [[(c, n) for c, n in g] for g in
                                  near_groups({c: len(l) for c, l in stats["colors"].items()})],
    }


def print_report(r, src_dir, top):
    print(f"== Style audit: {src_dir} ==")
    kinds = ", ".join(f"{n} {k}" for k, n in sorted(r["files"].items()))
    print(f"Files: {kinds or 'none'} | style blocks: {r['style_blocks']} | "
          f"tokens file: {r['tokens_file'] or '(none)'}")
    print(f"Token adoption: {r['var_declarations']} var() vs {r['literals_outside_tokens']} literal "
          f"declarations ({r['var_pct']}% var)")
    labels = [("colors", "Colors"), ("radii", "Radii"), ("shadows", "Shadows"),
              ("font_sizes", "Font sizes"), ("z_indexes", "z-index values")]
    for key, label in labels:
        rows = r["top"][key]
        print(f"\n-- {label}: {len(rows)} distinct (top {min(top, len(rows))})")
        for value, n, locs in rows[:top]:
            print(f"  {value[:60]:<60} x{n:<4} {', '.join(locs)}")
    if r["near_duplicate_colors"]:
        print("\n-- Near-duplicate color groups (consider one token each)")
        for g in r["near_duplicate_colors"][:top]:
            print("  " + "  ".join(f"{c} x{n}" for c, n in g))
    print(f"\n-- Gradients: {r['gradients']}")
    print(f"-- @media queries: {r['media_queries']}")
    for m in r["media"][:top]:
        print(f"  {m['file']}:{m['line']}  {m['condition']}")
    print(f"\n-- Fixed/sticky pixel offsets: {len(r['fixed_offsets'])}")
    for o in r["fixed_offsets"][:top]:
        print(f"  {o['file']}:{o['line']}  {o['selector']} {{ {o['property']}: {o['value']} }}")
    print(f"\n-- Class selectors declared in more than one file: {r['duplicated_selector_count']}")
    dups = sorted(r["duplicated_selectors"].items(), key=lambda kv: (-len(kv[1]), kv[0]))
    for sel, fl in dups[:top]:
        print(f"  {sel:<24} {len(fl)} files: {', '.join(fl[:4])}{' ...' if len(fl) > 4 else ''}")
    print("\n-- Hard-coded declarations per file (top)")
    for f, n in list(r["per_file_literals"].items())[:top]:
        print(f"  {n:>4}  {f}")


KEYS = ["distinct_colors", "distinct_radii", "distinct_shadows", "distinct_font_sizes",
        "distinct_z_indexes", "gradients", "media_queries", "duplicated_selector_count",
        "literals_outside_tokens", "var_pct"]


def compare(before, after):
    print("\n== Baseline comparison (before -> after) ==")
    for k in KEYS:
        b, a = before.get(k, 0), after.get(k, 0)
        print(f"  {k:<28} {b:>7} -> {a:<7} ({a - b:+g})")
    return after["literals_outside_tokens"] <= before.get("literals_outside_tokens", 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src_dir")
    ap.add_argument("--json", dest="json_out")
    ap.add_argument("--baseline")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--tokens-file")
    args = ap.parse_args()
    if not os.path.isdir(args.src_dir):
        sys.exit(f"error: {args.src_dir} is not a directory")
    tokens = args.tokens_file
    if not tokens:
        for root, _, names in os.walk(args.src_dir):
            if "tokens.css" in names:
                tokens = os.path.join(root, "tokens.css")
                break
    result = scan(args.src_dir, tokens)
    print_report(result, args.src_dir, args.top)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2)
        print(f"\nWrote {args.json_out}")
    if args.baseline:
        with open(args.baseline, encoding="utf-8") as fh:
            before = json.load(fh)
        if not compare(before, result):
            print("\nFAIL: hard-coded values outside the tokens file increased.")
            sys.exit(1)


if __name__ == "__main__":
    main()
