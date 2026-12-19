#!/usr/bin/env python3
"""Split one Gemini meeting export into quick-notes.md, full-notes.md, transcript.md + images/.

Drive's markdown export of a "Notes by Gemini" doc puts every tab in one file, in order:
Quick notes, Full notes, Transcript. Each tab after the first starts with a bare date line
("Mar 3, 2026") followed by a "## " heading. The screenshots sit as base64 at the very end,
after the transcript, even though the full notes use them. This writes each tab to its own
file, decodes the screenshots to images/, and puts each image link in the file that uses it.

Never overwrites a file that already exists: the raw folder is frozen.

    python3 -I split_export.py <downloaded.md> <meeting-folder>
    python3 -I split_export.py            # self-check
"""
import base64, pathlib, re, sys

# [image1]: <data:image/png;base64,iVBOR...>
IMG = re.compile(
    r'^\[([^\]\r\n]+)\]: <data:image/([a-zA-Z0-9.+-]+);base64,([A-Za-z0-9+/=\s]+)>$',
    re.MULTILINE,
)
EXT = {"jpeg": "jpg", "svg+xml": "svg"}
DATE = re.compile(r"^[A-Z][a-z]{2} \d{1,2}, \d{4}\s*$")
TRANSCRIPT = re.compile(r"^## \*\*.*Transcript\*\*\s*$", re.MULTILINE)
ENDED = re.compile(r"Transcription ended after (\d\d:\d\d:\d\d)")


def extract_images(text, out):
    """Decode every data: image to out/images/; return text with local links + a {name: def line} map."""
    defs = {}

    def sub(m):
        name, kind, payload = m.group(1), m.group(2).lower(), m.group(3)
        try:
            data = base64.b64decode(re.sub(r"\s+", "", payload), validate=True)
        except Exception as e:
            print(f"  skipped [{name}]: undecodable ({e})", file=sys.stderr)
            return m.group(0)
        # ponytail: trusts the declared type; sniff magic bytes if a doc ever mislabels
        fname = f"{name}.{EXT.get(kind, kind)}"
        f = out / "images" / fname
        if f.exists():
            print(f"  kept   {f} (already there, the raw folder is frozen)")
        else:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
        defs[name] = f"[{name}]: images/{fname}"
        return ""

    return IMG.sub(sub, text), defs


def tabs(text):
    """Cut at each bare date line whose next non-blank line is a '## ' heading."""
    lines = text.splitlines(keepends=True)
    starts = [0]
    for i, line in enumerate(lines):
        if i and DATE.match(line):
            nxt = next((n for n in lines[i + 1:] if n.strip()), "")
            if nxt.startswith("## "):
                starts.append(i)
    return ["".join(lines[a:b]) for a, b in zip(starts, starts[1:] + [len(lines)])]


def label(part):
    if TRANSCRIPT.search(part):
        return "transcript"
    if "Quick notes tab" in part:
        return "quick-notes"
    return "full-notes"


def split_export(src, out):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    text, defs = extract_images(pathlib.Path(src).read_text(encoding="utf-8"), out)
    parts = {}
    for part in tabs(text):
        name = label(part)
        if name in parts:
            sys.exit(f"two tabs look like {name}.md; check {src} by eye")
        used = [d for n, d in defs.items() if f"[{n}]" in part]
        parts[name] = part.rstrip() + "\n" + ("\n" + "\n\n".join(used) + "\n" if used else "")
    written = []
    for name, body in parts.items():
        f = out / f"{name}.md"
        if f.exists():
            print(f"  kept   {f} (already there, the raw folder is frozen)")
            continue
        f.write_text(body, encoding="utf-8")
        written.append(f.name)
        print(f"  wrote  {f}  ({body.count(chr(10))} lines)")
    print(f"  images {len(defs)} -> {out}/images/")
    m = ENDED.search(parts.get("transcript", ""))
    print(f"  transcript ends at {m.group(1)}" if m else "  no 'Transcription ended' line found")
    return sorted(parts), written


def _self_check():
    import tempfile
    png = base64.b64encode(b"\x89PNG\r\n\x1a\n fake").decode()
    export = (
        "*Please **rate the new Quick notes tab** by taking a survey.*\n\n## **Sync**\n\n"
        "Mar 3, 2026  \nPeople\n\n## **Next steps**\n- [ ] do it\n\n"
        "Mar 3, 2026\n\n## **Sync**\n\nInvited A B\n\n![][image1]\n\n"
        "Mar 3, 2026\n\n## **Sync \\- Transcript**\n\n### **00:00:10**\n\nhello\n\n"
        "### **Transcription ended after 00:30:00**\n\n"
        f"[image1]: <data:image/png;base64,{png}>\n"
    )
    with tempfile.TemporaryDirectory() as d:
        src = pathlib.Path(d) / "export.md"
        src.write_text(export, encoding="utf-8")
        out = pathlib.Path(d) / "meeting"
        names, written = split_export(src, out)
        assert names == ["full-notes", "quick-notes", "transcript"], names
        q, f, t = ((out / f"{n}.md").read_text(encoding="utf-8") for n in ("quick-notes", "full-notes", "transcript"))
        assert "Next steps" in q and "Invited" not in q, q
        assert "Invited" in f and f.rstrip().endswith("[image1]: images/image1.png"), f
        assert "hello" in t and "image1" not in t and "base64" not in t, t
        assert (out / "images/image1.png").read_bytes().startswith(b"\x89PNG")
        assert split_export(src, out)[1] == [], "second run must not overwrite"
        # older shape: a notes-only doc with no tabs is one file
        src.write_text("Mar 1, 2026\n\n## **Old**\n\nnotes\n", encoding="utf-8")
        assert split_export(src, pathlib.Path(d) / "old")[0] == ["full-notes"]
    print("self-check ok")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        _self_check()
    elif len(sys.argv) == 3:
        split_export(sys.argv[1], sys.argv[2])
    else:
        sys.exit(__doc__)
