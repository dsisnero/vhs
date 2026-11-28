#!/usr/bin/env python3
"""Re-key the curated parity ledger for the tree-sitter ID migration.

This is one-off migration tooling, not a gate. The gates live in the
cross-language-crystal-parity skill and are invoked through `scripts/check_parity.sh`.

The curated ledger (`plans/inventory/go_port_inventory.tsv`) keys its rows by the
discovery's API id: `file.go::kind::Name`. Switching the discovery backend from
`regex` to `tree-sitter` changes those ids (kinds are relabelled and unexported
declarations appear), so the ledger has to be re-keyed before
`PARITY_PARSER=tree-sitter make inventory` can be green.

Because the tree-sitter id set is a superset of the regex one once the kind
segment is dropped, no curated row is lost: each row keeps its status, refs and
note, and gains the new kind. Anything left over is a new row that needs review.

Modes:
  --check     Verify the migration is lossless and print counts.
  --report    Print the worksheet for the new rows (TSV: id, kind, suggested status, evidence).
  --write     Write the re-keyed ledger to --out.

Example:
  python3 scripts/tree_sitter_id_migration.py --check
  python3 scripts/tree_sitter_id_migration.py --report
  python3 scripts/tree_sitter_id_migration.py --write --out /tmp/ledger.tsv
"""

from __future__ import annotations

import argparse
import collections
import sys
from pathlib import Path

LEDGER = "plans/inventory/go_port_inventory.tsv"
TREE_SITTER_SOURCE = "plans/inventory/tree-sitter/go_source_parity.tsv"
TREE_SITTER_TEST = "plans/inventory/tree-sitter/go_test_parity.tsv"

# Statuses the curated ledger may carry.
STATUSES = ("ported", "partial", "in_progress", "missing", "intentional_divergence")

# Rows whose status is already known from the porting work, keyed by the full
# tree-sitter id. Everything else needs a reviewer.
KNOWN = {
    "man.go::function::markdownManual": ("ported", "Man.markdown_manual"),
    "man.go::function::sanitizeMarkdown": ("ported", "Man.sanitize_markdown"),
    "man.go::function::sanitizeSpecial": ("ported", "Man.sanitize_special"),
    "man.go::const::specialChar": ("ported", "Man::SPECIAL_CHAR"),
    "man.go::var::manCmd": ("ported", "src/vhs.cr `man_command`"),
    "serve.go::class::config": ("intentional_divergence", "no Crystal SSH server; see plans/parity.md"),
    "serve_unix.go::function::dropUserPrivileges": (
        "intentional_divergence",
        "part of the unported SSH service (serve.go)",
    ),
    "serve_windows.go::function::dropUserPrivileges": (
        "intentional_divergence",
        "part of the unported SSH service (serve.go)",
    ),
    "tty.go::function::randomPort": ("ported", "Tty.random_port"),
    "tty.go::function::buildTtyCmd": ("ported", "Tty.build_tty_args"),
    "main.go::function::ensureDependencies": (
        "missing",
        "root command does not check for ffmpeg/ttyd/shell before evaluating",
    ),
}


class Row:
    """One ledger row: `source_id`, then the remaining tab-separated fields."""

    def __init__(self, line: str) -> None:
        self.parts = line.split("\t")
        self.source_id = self.parts[0]

    @property
    def fields(self) -> list[str]:
        return self.parts

    @property
    def header(self) -> bool:
        return self.source_id.startswith("#")

    @property
    def test_row(self) -> bool:
        return "::test::" in self.source_id

    @property
    def normalized(self) -> str:
        file, _kind, name = self.source_id.split("::", 2)
        return f"{file}::{name}"

    @property
    def kind(self) -> str:
        return self.source_id.split("::")[1]

    @property
    def status(self) -> str:
        return self.parts[2] if len(self.parts) > 2 else ""

    def rekeyed(self, new_id: str) -> str:
        parts = list(self.parts)
        parts[0] = new_id
        if len(parts) > 1:
            parts[1] = new_id.split("::")[1]
        return "\t".join(parts)

    def __str__(self) -> str:
        return "\t".join(self.parts)


def read_rows(path: str) -> list[Row]:
    rows = []
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        rows.append(Row(line))
    return rows


def manifest_ids(path: str) -> list[str]:
    return [r.source_id for r in read_rows(path) if not r.header]


def plan(ledger: str, manifest: str) -> tuple[list[Row], dict[str, list[str]], list[str]]:
    """Return (curated source rows, new ids by normalized id, tests in manifest)."""
    rows = [r for r in read_rows(ledger) if not r.header]
    curated = [r for r in rows if not r.test_row]
    ids = manifest_ids(manifest)

    by_normalized: dict[str, list[str]] = collections.defaultdict(list)
    for item in ids:
        file, _kind, name = item.split("::", 2)
        by_normalized[f"{file}::{name}"].append(item)

    orphans = [r.source_id for r in curated if r.normalized not in by_normalized]
    curated_normalized = {r.normalized for r in curated}
    new = [i for i in ids if i.split("::", 2)[0] + "::" + i.split("::", 2)[2] not in curated_normalized]
    return curated, by_normalized, new, orphans


def check(ledger: str, manifest: str) -> int:
    curated, by_normalized, new, orphans = plan(ledger, manifest)

    changed = [r for r in curated if by_normalized[r.normalized][0] != r.source_id]
    unchanged = [r for r in curated if by_normalized[r.normalized][0] == r.source_id]
    ambiguous = [r for r in curated if len(by_normalized[r.normalized]) > 1]

    print(f"curated source rows : {len(curated)}")
    print(f"tree-sitter items   : {sum(len(v) for v in by_normalized.values())}")
    print(f"unchanged ids       : {len(unchanged)}")
    print(f"re-keyed ids        : {len(changed)}")
    print(f"new rows to review  : {len(new)}")
    print(f"curated rows lost   : {len(orphans)}")
    if ambiguous:
        print(f"ambiguous matches   : {len(ambiguous)}")
        for row in ambiguous:
            print(f"  {row.source_id} -> {by_normalized[row.normalized]}")
    for orphan in orphans:
        print(f"  LOST {orphan}")

    kinds = collections.Counter(r.kind for r in curated)
    new_kinds = collections.Counter(i.split("::")[1] for i in new)
    print(f"\ncurated kinds       : {dict(sorted(kinds.items()))}")
    print(f"new-row kinds       : {dict(sorted(new_kinds.items()))}")
    return 1 if orphans or ambiguous else 0


def report(ledger: str, manifest: str, test_manifest: str) -> int:
    """Print the worksheet as TSV: one line per new row, sorted by file then id."""
    curated, by_normalized, _new, _orphans = plan(ledger, manifest)
    curated_normalized = {r.normalized for r in curated}
    new = sorted(
        (i for items in by_normalized.values() for i in items
         if i.split("::", 2)[0] + "::" + i.split("::", 2)[2] not in curated_normalized),
        key=lambda i: (i.split("::")[0], i),
    )

    print("id\tkind\tsuggested_status\tevidence")
    for item in new:
        file_, kind, name = item.split("::", 2)
        status, evidence = KNOWN.get(item, ("", ""))
        # `-` rather than an empty cell, so no row ends in a tab (a pre-commit
        # hook rejects trailing whitespace, and TSV rows would otherwise end in
        # one whenever the last columns are blank).
        print(f"{item}\t{kind}\t{status or '-'}\t{evidence or '-'}")

    if test_manifest:
        tests = manifest_ids(test_manifest)
        real = [t for t in tests if "::test::" in t]
        print(
            f"# test manifest: {len(tests)} items, {len(real)} of them ::test:: "
            f"(the curated ledger carries {len([r for r in read_rows(ledger) if not r.header and r.test_row])}); "
            "tree-sitter also reports every Go test as ::function::TestX",
            file=sys.stderr,
        )
    return 0


def write(ledger: str, manifest: str, out: str) -> int:
    curated, by_normalized, _new, orphans = plan(ledger, manifest)
    if orphans:
        print(f"{len(orphans)} curated rows have no tree-sitter id; refusing to write", file=sys.stderr)
        return 1

    source_lines: list[str] = []
    test_lines: list[str] = []
    changed = 0
    covered = set()

    for row in curated:
        new_id = by_normalized[row.normalized][0]
        covered.add(new_id)
        changed += 1 if new_id != row.source_id else 0
        source_lines.append(row.rekeyed(new_id))

    # New rows are emitted as `missing` so the tree-sitter gate can be exercised
    # mechanically; replacing that status with the evidence is the review step.
    pending_note = "Pending classification for the tree-sitter migration; see plans/parity/tree-sitter-migration.md."
    pending = 0
    for item in by_normalized.values():
        for new_id in item:
            if new_id in covered:
                continue
            _file, kind, _name = new_id.split("::", 2)
            status, evidence = KNOWN.get(new_id, ("missing", ""))
            note = f"{evidence}. {pending_note}" if evidence else pending_note
            source_lines.append(f"{new_id}\t{kind}\t{status}\t-\t{note}")
            pending += 1

    for row in read_rows(ledger):
        if row.header or not row.test_row:
            continue
        test_lines.append(str(row))

    kinds = sorted({line.split("\t")[0].split("::")[1] for line in source_lines + test_lines})
    header = [
        "# source_id\tkind\tstatus\tcrystal_refs\tnotes",
        f"# kinds={','.join(kinds)}",
    ]

    Path(out).write_text("\n".join(header + source_lines + test_lines) + "\n")
    print(
        f"wrote {out}: {len(source_lines)} source rows ({changed} re-keyed, {pending} pending), "
        f"{len(test_lines)} test rows"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ledger", default=LEDGER)
    parser.add_argument("--manifest", default=TREE_SITTER_SOURCE)
    parser.add_argument("--test-manifest", default=TREE_SITTER_TEST)
    parser.add_argument("--out", default="")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--report", action="store_true")
    group.add_argument("--write", action="store_true")
    args = parser.parse_args()

    if args.check:
        return check(args.ledger, args.manifest)
    if args.report:
        return report(args.ledger, args.manifest, args.test_manifest)
    return write(args.ledger, args.manifest, args.out)


if __name__ == "__main__":
    sys.exit(main())
