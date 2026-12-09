# Release fingerprints

This repository is a dated public record of what an investment research service has published. Each time the
service publishes, it takes one fingerprint of everything it has published so far and posts it here. A
fingerprint is a 64-character code. It changes if a single word, number or verdict anywhere in the record
changes, and it reveals nothing about what the record says.

## What this lets you check

If we tell you that on a past date we said something about a company, we can give you that item exactly as we
published it, with the few codes needed to connect it to the fingerprint posted that day. You can then check,
with the script in this repository, that the item is word for word part of what we had published on that day,
and that the posted line has not been changed since.

We cannot add, drop or rewrite a past release without breaking every fingerprint after it, because each
fingerprint contains the one before it.

## Where the dates come from

Each file here is stamped with OpenTimestamps (opentimestamps.org), and the proof sits beside it as
`<file>.ots`. Only the file's hash is sent out; free public calendars combine many hashes into one Bitcoin
transaction. Once that transaction is in a block, the proof shows the file existed by that block's time, and
you can check it against Bitcoin without trusting us, GitHub or the calendars. A new proof is pending for some
hours until its block. The commit history of this repository is a second, weaker clock.

## The files

- `back-history/pinned-on-YYYY-MM-DD.txt`: the releases published before this record was first posted. They
  were worked out from the stored record and first made public on the date in the file's name, so they prove
  that those records existed by that date, not on the dates shown on each line.
- `YYYY/MM/YYYY-MM-DD.txt`: every later release, in the file for the day it was published (UTC).
- One line per release: release number, the moment it was published (UTC), how many items the record held,
  the record's root, and the fingerprint. The count is for information: it is not part of the fingerprint,
  and only the file's timestamp proof covers it.

## The formulas (method v1)

`|` is the plain character, written between the parts. Every hash is SHA-256, written as 64 lowercase hex
characters.

1. Each item's content hash is SHA-256 of the item written one fixed way: a JSON object with the keys
   `payload`, `sources` (sorted), `producer`, `version` and, when there are any, `input_sources` (sorted);
   keys sorted, no spaces, characters outside ASCII written as themselves.
2. Each item has a private salt of 32 random bytes, shown only with a proof of that item.
   `leaf = SHA-256( salt as hex | item kind | item key | content hash )`
3. The leaves are sorted by item kind, then item key, character by character. Neighbouring pairs are joined,
   `node = SHA-256( "node" | left | right )`, level by level, until one remains: the root. A last odd one
   moves up a level unchanged. A record with no items has the root SHA-256 of nothing.
4. `fingerprint = SHA-256( "release" | release number | published at | root | previous fingerprint )`, the
   moment written in UTC as `2026-11-30T01:31:33.770388Z`. The first release's previous fingerprint is 64
   zeros.

The record at a release is, for each item, its newest version among everything published up to and including
that release. An item we withdrew stays in the record as a withdrawal.

## How to check

You need Python 3 and nothing else.

    python check_fingerprint.py chain .
    python check_fingerprint.py item proof.json .

The first recomputes every posted fingerprint from its line and the line before it. The second checks one
item we have given you against the posted record.

To check a date proof, drop the `.ots` file and then the file itself on the Stamp & Verify box at
opentimestamps.org, or, with a Bitcoin node of your own, install the OpenTimestamps client
(`pip install opentimestamps-client`) and run `ots verify <file>.ots` beside the file.
