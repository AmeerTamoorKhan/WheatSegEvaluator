"""
encode_masks.py
───────────────
Encodes all GT mask PNGs from masks/gt/ to base64 and saves them as
individual .b64 text files in the embedded/ folder.

Also injects them into index.html automatically.

Usage:
    python encode_masks.py

Run once. Subsequent runs skip encoding if .b64 files already exist.
"""

import os
import base64
import re

# ── PATHS (edit these if needed) ─────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
GT_DIR     = os.path.join(BASE_DIR, "masks", "gt")
EMBED_DIR  = os.path.join(BASE_DIR, "embedded")
HTML_FILE  = os.path.join(BASE_DIR, "index.html")

# ─────────────────────────────────────────────────────────────────────────────

def encode_masks():
    """Encode all PNG masks in GT_DIR to base64 .b64 files in EMBED_DIR."""
    os.makedirs(EMBED_DIR, exist_ok=True)

    png_files = sorted([f for f in os.listdir(GT_DIR) if f.lower().endswith(".png")])
    if not png_files:
        print(f"[!] No PNG files found in: {GT_DIR}")
        return []

    encoded = []
    new_count = 0
    skip_count = 0

    for fname in png_files:
        name = os.path.splitext(fname)[0]
        b64_path = os.path.join(EMBED_DIR, f"{name}.b64")

        # ── CHECK: skip if already encoded ──
        if os.path.exists(b64_path):
            print(f"  [skip] {name}.b64 already exists")
            skip_count += 1
        else:
            png_path = os.path.join(GT_DIR, fname)
            with open(png_path, "rb") as f:
                b64_data = base64.b64encode(f.read()).decode("utf-8")
            with open(b64_path, "w") as f:
                f.write(b64_data)
            print(f"  [ok]   Encoded → {name}.b64  ({len(b64_data)//1024} KB)")
            new_count += 1

        encoded.append(name)

    print(f"\n  ✓ {len(encoded)} masks ready  ({new_count} new, {skip_count} skipped)")
    return encoded


def load_embedded(names):
    """Load .b64 files from EMBED_DIR and return a dict {name: data_uri}."""
    data = {}
    for name in names:
        b64_path = os.path.join(EMBED_DIR, f"{name}.b64")
        if os.path.exists(b64_path):
            with open(b64_path, "r") as f:
                b64 = f.read().strip()
            data[name] = f"data:image/png;base64,{b64}"
        else:
            data[name] = "null"
            print(f"  [!] Missing: {name}.b64")
    return data


def inject_into_html(gt_data):
    """Replace the GT_RAW block in index.html with fresh embedded data."""
    if not os.path.exists(HTML_FILE):
        print(f"\n[!] index.html not found at: {HTML_FILE}")
        print("    Skipping HTML injection.")
        return

    with open(HTML_FILE, "r", encoding="utf-8") as f:
        html = f.read()

    # Build the JS object string
    entries = []
    for name, uri in gt_data.items():
        if uri == "null":
            entries.append(f'  "{name}": null')
        else:
            entries.append(f'  "{name}": "{uri}"')

    new_block = "const GT_RAW = {\n" + ",\n".join(entries) + "\n};"

    # Replace existing GT_RAW block using regex
    pattern = r"const GT_RAW\s*=\s*\{[\s\S]*?\};"
    if re.search(pattern, html):
        new_html = re.sub(pattern, new_block, html)
        with open(HTML_FILE, "w", encoding="utf-8") as f:
            f.write(new_html)
        print(f"\n  ✓ index.html updated with {len(gt_data)} GT masks embedded")
    else:
        print("\n  [!] Could not find GT_RAW block in index.html — skipping injection")
        print("      Make sure index.html contains: const GT_RAW = { ... };")


def main():
    print("=" * 55)
    print("  WheatSeg — GT Mask Encoder")
    print("=" * 55)
    print(f"\n  GT folder  : {GT_DIR}")
    print(f"  Embed folder: {EMBED_DIR}")
    print(f"  HTML file  : {HTML_FILE}")
    print()

    # Step 1: Encode (skip existing)
    print("── Step 1: Encoding masks ──────────────────────────────")
    names = encode_masks()
    if not names:
        return

    # Step 2: Load from embedded folder
    print("\n── Step 2: Loading embedded data ───────────────────────")
    gt_data = load_embedded(names)
    loaded = sum(1 for v in gt_data.values() if v != "null")
    print(f"  ✓ Loaded {loaded}/{len(names)} base64 entries")

    # Step 3: Inject into HTML
    print("\n── Step 3: Injecting into index.html ───────────────────")
    inject_into_html(gt_data)

    print("\n" + "=" * 55)
    print(f"  Done! {loaded} masks embedded into index.html")
    print("  Open index.html in a browser — no server needed.")
    print("=" * 55)


if __name__ == "__main__":
    main()