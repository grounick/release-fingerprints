"""
check_fingerprint.py: check the published release fingerprints yourself, with nothing but Python 3.

Two checks, each from the files in this repository (download or clone it first):

  python check_fingerprint.py chain .
      Reads every record file in the folder (the day files and the back history), puts the lines in
      release order and recomputes each fingerprint from its own line and the line before it. Any change
      to any posted line, or a release dropped from the middle, breaks every fingerprint after it.

  python check_fingerprint.py item proof.json .
      Checks one published item against the posted record. We give you `proof.json` when you ask about
      an item: the item as we published it, its salt and its path. The script recomputes the item's
      content hash from the item itself, its leaf, climbs the path to the root, and compares that root
      with the one posted for that release.

The formulas are in README.md, word for word the same as the code below. This file uses only the Python
standard library, so you can read every line of it.
"""
import hashlib
import json
import os
import sys

METHOD = "v1"
ZEROS = "0" * 64
HEX = set("0123456789abcdef")


def sha(text):
    """SHA-256 of a piece of text (as UTF-8 bytes), written as 64 lowercase hex characters."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def content_hash(item):
    """An item's own content hash: SHA-256 of the item written one fixed way (keys sorted, no spaces).
    `item` holds payload, sources, producer, producer_version and, when it has any, input_sources."""
    body = {"payload": item["payload"], "sources": sorted(item["sources"]),
            "producer": item["producer"], "version": item["producer_version"]}
    if item.get("input_sources"):
        body["input_sources"] = sorted(item["input_sources"])
    return sha(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False))


def leaf_hash(salt_hex, item_kind, item_key, content_hash_hex):
    """leaf = SHA-256( salt as hex | item_kind | item_key | content_hash )"""
    return sha(salt_hex + "|" + item_kind + "|" + item_key + "|" + content_hash_hex)


def node_hash(left, right):
    """node(a, b) = SHA-256( "node" | a | b )"""
    return sha("node|" + left + "|" + right)


def root_from_path(leaf, path):
    """Climb from a leaf to the root. `path` is a list of [side, hash], bottom first; side "left" means
    the given hash sits on the left of ours."""
    h = leaf
    for side, other in path:
        h = node_hash(other, h) if side == "left" else node_hash(h, other)
    return h


def chain_fingerprint(release, went_live_at, root, previous):
    """fingerprint = SHA-256( "release" | release number | went_live_at | root | previous fingerprint )"""
    return sha("release|" + str(int(release)) + "|" + went_live_at + "|" + root + "|" + previous)


class RecordError(Exception):
    """A record file that cannot be read as posted lines (a malformed line, a release posted twice)."""


def read_records(folder):
    """Every posted line under `folder`: {release: (went_live_at, items, root, fingerprint, file)}."""
    lines = {}
    for top, _dirs, files in os.walk(folder):
        if ".git" in top.split(os.sep):
            continue
        for name in sorted(files):
            if not name.endswith(".txt"):
                continue
            path = os.path.join(top, name)
            with open(path, encoding="utf-8") as fh:
                for n, raw in enumerate(fh, 1):
                    line = raw.strip()
                    if not line or line.startswith("#"):
                        continue
                    parts = line.split()
                    if len(parts) != 5:
                        raise RecordError(f"{path} line {n}: expected 5 fields, found {len(parts)}")
                    release, live, items, root, fp = parts
                    if int(release) in lines:
                        raise RecordError(f"release {release} is posted twice ({lines[int(release)][4]} and {path})")
                    lines[int(release)] = (live, int(items), root, fp, path)
    return lines


def check_chain(folder):
    try:
        lines = read_records(folder)
    except RecordError as exc:
        print(f"BROKEN: {exc}")
        return 1
    if not lines:
        print("No record lines found under", folder)
        return 1
    previous = ZEROS
    for release in sorted(lines):
        live, items, root, fp, path = lines[release]
        if not (len(root) == 64 and set(root) <= HEX and len(fp) == 64 and set(fp) <= HEX):
            print(f"BROKEN at release {release} ({path}): not a 64-character hex root or fingerprint")
            return 1
        if chain_fingerprint(release, live, root, previous) != fp:
            print(f"BROKEN at release {release} ({path}): its fingerprint does not follow from its line "
                  f"and the line before it")
            return 1
        previous = fp
    first, last = min(lines), max(lines)
    print(f"OK: {len(lines)} releases, {first} to {last}; every fingerprint follows from its line and the one before.")
    print(f"The newest fingerprint is {previous}.")
    return 0


def check_item(proof_file, folder):
    with open(proof_file, encoding="utf-8") as fh:
        proof = json.load(fh)
    if proof.get("method") != METHOD:
        print(f"This script checks method {METHOD}; the proof says {proof.get('method')!r}.")
        return 1
    try:
        lines = read_records(folder)
    except RecordError as exc:
        print(f"BROKEN: {exc}")
        return 1
    release = int(proof["release"])
    if release not in lines:
        print(f"Release {release} is not posted in {folder}.")
        return 1
    live, items, root, fp, path = lines[release]
    ch = content_hash(proof["item"])
    if ch != proof["content_hash"]:
        print("NO MATCH: the item as given does not have the content hash the proof names.")
        return 1
    leaf = leaf_hash(proof["salt"], proof["item_kind"], proof["item_key"], ch)
    if root_from_path(leaf, proof["path"]) != root:
        print(f"NO MATCH: the item does not climb to the root posted for release {release} ({path}).")
        return 1
    print(f"MATCH: {proof['item_kind']} {proof['item_key']} is word for word part of the record posted for "
          f"release {release}, live at {live} ({path}).")
    print("Run the chain check too, to see that the line itself has not been changed since.")
    return 0


def main(argv):
    if len(argv) == 2 and argv[0] == "chain":
        return check_chain(argv[1])
    if len(argv) == 3 and argv[0] == "item":
        return check_item(argv[1], argv[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
