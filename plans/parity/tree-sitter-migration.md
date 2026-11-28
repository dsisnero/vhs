# Tree-sitter ID migration

The parity ledger keys every row by the discovery's API id, `file.go::kind::Name`.
Switching the discovery backend from `regex` to `tree-sitter` changes those ids,
so the curated ledger has to be re-keyed before the backend can change. This file
is the plan for that switch; the mechanical tooling and the generated manifests
are already on this branch.

Status: **prep merged to `main`, classification pending.** `main` still uses the
regex ledger, and `make inventory` is green there. The prep landed through
`parity-tree-sitter-ids` (`29c64a4`), which is now merged.

## Why the ids change

| | `regex` (current) | `tree-sitter` (target) |
| --- | --- | --- |
| how | line patterns | Go grammar (chiasmus `v0.3.4`) |
| sees | exported identifiers only | every declaration |
| kinds | `func`, `const`, `type`, `struct`, `method` | `function`, `const`, `class`, `method`, `test` |

Measured against the pinned tree (`vendor/vhs`, `04e743a9fac3f9e0f0beb42de2363a2fe6137f44`):

| | count |
| --- | --- |
| curated source rows today | 231 |
| regex manifest | 231 |
| tree-sitter manifest | 378 |
| ids that do not change | 145 |
| ids that only change kind (`func`→`function`, `struct`/`type`→`class`) | 86 |
| new rows needing a status | 147 |
| curated rows the tree-sitter set loses | **0** |

The zero matters: after dropping the kind segment the tree-sitter set is a
superset, so every status, `crystal_refs` entry and note survives the re-key.
`scripts/tree_sitter_id_migration.py --check` re-verifies that invariant.

All 147 new rows are unexported declarations — exactly what the regex layer
cannot see. They are why `serve.go`, `man.go`, `main.go` and `tty.go` have never
been ledger rows at all.

## What is committed

- `plans/inventory/tree-sitter/go_source_parity.tsv` — 378 source items
  (`chiasmus-tree-sitter` backend, recorded in the sibling `.metadata.json`).
- `plans/inventory/tree-sitter/go_test_parity.tsv` — 45 test items.
- `plans/inventory/tree-sitter/worksheet.tsv` — the 147 new ids with a
  `suggested_status` and `evidence` column; 10 are pre-filled from the porting
  work (man.go, tty.go, serve\*.go, and `main.go::function::ensureDependencies`,
  which is a real gap: the root command never checks for `ffmpeg`/`ttyd`).
- `scripts/tree_sitter_id_migration.py` — one-off migration tooling (not a gate):
  `--check` proves the re-key is lossless, `--write` emits the re-keyed ledger,
  `--report` regenerates the worksheet.

## Why this is not a config change

1. **The gate is strict.** Any manifest item without a ledger row fails
   `check_port_inventory.rb`, so a half-migrated ledger is red. Verified: a
   provisional ledger with all 147 rows staged as `missing` passes the gate under
   `--parser tree-sitter` with strict refs (378 items tracked). That proves the
   ids and refs, not the statuses.
2. **147 statuses need evidence.** Each row needs `ported` / `partial` /
   `in_progress` / `missing` / `intentional_divergence`, a `crystal_refs` entry,
   and a note saying what was actually ported. Some are already known
   (`man.go`, `tty.go`, `serve*.go`); the rest are the work — `parser/parser.go`
   alone adds 23.
3. **Vocabulary and tooling move with it.** The ledger's `# kinds=` header, the
   parser mode in `AGENTS.md`/`plans/parity.md`, `check_kind_vocabulary.py`
   (currently "6 kinds, no drops"), and the `backend` field in the manifests.
4. **Two scope decisions are required, and neither has an obvious answer:**
   - `examples/neofetch/colorize-ascii.go` contributes 3 items. It is a demo
     program, not the vhs package surface; excluding it is a manifest scope
     change, which the skill treats as reviewed configuration.
   - The test manifest grows 17 → 45 because tree-sitter also reports test
     helpers (`requireDefaultTheme`, …) and constants
     (`numberOfCommandFuncs`). It also reports **every Go test twice**, as
     `::function::TestX` and `::test::TestX`, so the test manifest needs a dedup
     rule before it replaces the regex one. The 17 curated `::test::` ids are
     already valid as-is.

## Recipe

```bash
SK="${HOME}/.agents/skills/crystal_forge/skills/cross-language-crystal-parity"

# 1. Regenerate the manifests (already committed on this branch).
PORT_PARSER=tree-sitter "$SK/scripts/generate_source_parity_manifest.sh" \
  . plans/inventory/tree-sitter/go_source_parity.tsv vendor/vhs go
PORT_PARSER=tree-sitter "$SK/scripts/generate_test_parity_manifest.sh" \
  . plans/inventory/tree-sitter/go_test_parity.tsv vendor/vhs go

# 2. Re-key + stage the new rows, then classify them in worksheet.tsv.
python3 scripts/tree_sitter_id_migration.py --check
python3 scripts/tree_sitter_id_migration.py --write --out temp/ledger.migrated.tsv

# 3. Prove the mechanics before swapping the real files.
ruby "$SK/scripts/check_port_inventory.rb" --root . \
  --manifest temp/ledger.migrated.tsv --source vendor/vhs --language go \
  --parser tree-sitter
```

The final commit replaces `plans/inventory/go_{source,test}_parity.tsv` with the
tree-sitter manifests, moves the migrated ledger into
`plans/inventory/go_port_inventory.tsv`, flips `PARITY_PARSER`, and updates the
docs — in one commit, because the gate cannot be green in between.

## Notes for the reviewer

- `--write` stages new rows as `missing` on purpose: it makes the gate runnable
  while the classification is in progress. Do not commit a ledger that still has
  staged rows; `--check` reports how many remain.
- Pre-filled statuses in `worksheet.tsv` are evidence-backed; the empty ones are
  untouched and need a reviewer, not a guess.
- Once this lands, `serve.go`'s divergence and `main.go`'s missing dependency
  check become ledger rows instead of footnotes in `plans/parity.md`.
