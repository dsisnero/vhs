# Parity Plan — VHS Crystal

Curated feature roadmap for the Go → Crystal port. The generated manifests live
in `plans/inventory/`; per-symbol state belongs in
`plans/inventory/go_port_inventory.tsv`. Repo rules (gates, definition of done,
commit format) live in [`AGENTS.md`](../AGENTS.md) — this file tracks *where we
are*, not *how the repo works*.

## Where we are

- **Current focus:** the port is feature-complete against the pinned tree — every
  ledger row is `ported` or a documented divergence, and the CLI has every
  upstream subcommand except `serve`. What is left is a **ledger migration,
  not a port**: the tree-sitter discovery re-identifies rows, so the prep is
  committed and the classification is the next session's job. The regex ledger is
  authoritative and green; the tree-sitter manifests, re-key tool and 147-row
  worksheet live in
  [`plans/inventory/tree-sitter/`](inventory/tree-sitter), planned in
  [tree-sitter-migration.md](parity/tree-sitter-migration.md).
- **Next up:**
  1. **Classify the 137 open rows** in
     `plans/inventory/tree-sitter/worksheet.tsv` (10 of 147 are pre-filled).
     Biggest files first: `parser/parser.go` 23, `lexer/lexer.go` 19, `draw.go`
     14, `video.go` 12, `vhs.go` 11, `shell.go` 9, `themes.go` 8, `style.go` 7,
     `publish.go` 6, `main.go` 4, `command.go` 4. Each row needs a status, a
     `crystal_refs` entry and a note naming the real port (they are all
     unexported, so the mapping is usually direct: `inputToTape` →
     `Vhs.input_to_tape`, `sortedThemeNames` → `Vhs.sorted_theme_names`,
     `printError` → `Vhs.print_error`, …). Verify with
     `python3 scripts/tree_sitter_id_migration.py --check`.
  2. **Two scope decisions**, both in the migration plan: whether
     `examples/neofetch/colorize-ascii.go` (3 rows) is part of the vhs package
     surface, and the test-manifest dedup rule (tree-sitter reports every Go test
     twice, as `::function::TestX` and `::test::TestX`; manifest 45 items vs the
     ledger's 17).
  3. **The swap commit**: replace `plans/inventory/go_{source,test}_parity.tsv`
     with the tree-sitter ones, move the re-keyed ledger in, flip `PARITY_PARSER`
     and update the docs — one commit, because the gate cannot be green in
     between. Recipe, including the provisional-gate check that already passes
     today (378 items tracked), is in
     [tree-sitter-migration.md](parity/tree-sitter-migration.md).
  4. Decide `serve.go` whenever it matters: it needs an SSH *server*, and the only
     Crystal options are `ralsina/shirk` (libssh binding, one star, ~20 commits,
     native libssh) and `bararchy/crystal_ssh` (unmaintained since 2016). It stays
     an intentional divergence until that dependency is reviewed.
  5. Rebase the ledger when the `vendor/vhs` pin moves; it is a current-state
     artifact of `04e743a9`, never appended across versions.
- **Status by area:**
  - Token: all 85 `token/token.go` rows `ported` and `token_test.go::TestToCamel`
    ported — the spec carries the full 77-constant table, the 58-entry keyword
    table, and exact IsSetting/IsCommand/IsModifier membership sets.
  - Lexer: all 3 `lexer/lexer.go` rows `ported` and both upstream lexer tests
    ported — `spec/vhs/lexer_spec.cr` now replays the 81-expectation
    `TestNextToken` tape and the 199-expectation `all.tape` fixture table
    (checked in as `spec/fixtures/all.tape`).
  - Command execution: `Vhs.execute` wraps failures like upstream (keeping the
    original as the exception cause), flushes the test output after each
    successful command while recording, and falls back to a temp file when the
    test output directory cannot be created. Copy/Paste use a process-local
    clipboard instead of the OS one.
  - Input: `src/vhs/keys.cr` ports upstream `keys.go` (104 rune → `input.Key`
    entries with the `shift` helper), and `Type`/`Ctrl`/`Alt`/`Shift`/`Key`/
    `Paste` drive the Rod keyboard (KeyActions for modifier chains, textarea
    input for unmapped runes), matching upstream.
  - tty: `src/vhs/tty.cr` ports `tty.go` — random free port, the ttyd argument
    list (canvas renderer, sixel, custom glyphs, `--once`, `--writable`), and the
    shell command with its environment.
  - Command echo: `src/vhs/highlight.cr` ports `syntax.go::Highlight` (per-token
    option/argument styles, ENV `=`, faint hidden commands, elided source
    prefix) through the lipgloss styles, and the evaluator prints through it like
    upstream (header in colour, hidden/ignored commands faint).
  - Parser: all 12 `parser/parser.go` rows `ported` (`CommandType` mirrors
    upstream's alias) and all six upstream parser tests ported —
    `spec/vhs/parser_spec.cr` replays the
    23-command `TestParser` table, the four `TestParserErrors` strings with
    upstream line numbers, the six `TestParseCtrl` cases, the five
    `TestParseSource` and two `TestParseScreenshot` cases, and the full
    75-command `TestParseTapeFile` table (the old spot-check is gone).
  - Evaluate entrypoint: `EvaluatorOption` is `ported` (alias applied after
    stop, asserted by three specs); `Evaluate` itself is `partial` because the
    SET/OUTPUT/REQUIRE highlight print, dimension validation, and the render
    call are still missing. The unreachable duplicate `VHS#evaluate` (it
    re-implemented the same flow with different error handling and was the only
    caller of `VHS#render`) was deleted.
  - Errors / evaluate entrypoint: all 5 `error.go` rows `ported` in
    `src/vhs/error.cr` (moved out of `evaluator.cr` to mirror upstream's file
    layout): `InvalidSyntaxError`, `ERROR_COLUMN_OFFSET`, `underline`,
    `line_number`, and the `print_error`/`print_errors` gutter + caret renderer,
    all pinned by `spec/vhs/error_spec.cr`. `EvaluatorOption` is still absent.
  - Command dispatch / evaluator: all 41 `command.go` rows reconciled — 3
    `ported`, 14 `partial`, 23 `in_progress`, 1 `intentional_divergence`. Only
    Set Theme has upstream-asserted behavior; the rest record implementation
    presence and name the missing assertions.
  - Styles: `src/vhs/styles.cr` ports `style.go`'s lipgloss style set
    (Command/Faint/None/Keyword/URL/Number/String/Time/LineNumber/Error/Gray/
    ErrorFile) through the dsisnero/lipgloss shard, with a termenv-style profile
    detector (`NO_COLOR`, `COLORTERM`, `TERM`) applied by the CLI. The command
    echo and error printing render through those styles, so the escapes and
    padding come from the same model as upstream instead of hand-written codes.
  - Themes data: `themes.json` and `examples/demo.tape` are baked into the
    binary with `baked_file_system` (`src/vhs/assets/`, `src/vhs/assets.cr`),
    which is the port of upstream's `//go:embed`. They used to be read from the
    `vendor/vhs` checkout at runtime, which only worked inside this repo: an
    installed shard had no themes, so `Set Theme` reported every theme as
    missing. `spec/vhs/assets_spec.cr` pins both files byte for byte against the
    vendor copies and keeps exFAT `._*` sidecars out of the bake.
  - Style / theme colors: all 21 `style.go` rows reconciled — 20 `ported`
    (19 hex constants + `DefaultStyleOptions`, pinned by
    `spec/vhs/style_spec.cr`), 1 `partial` (`StyleOptions`: fields match
    upstream, but a bare `StyleOptions.new` defaults to the
    `DefaultStyleOptions` numbers where a Go zero value is `0`/`""`). The
    file's lipgloss style vars (`CommandStyle`, `ErrorStyle`, `ErrorFileStyle`,
    `LineNumberStyle`, …) are not in the ledger's kind vocabulary; they are
    ported in `src/vhs/styles.cr` and asserted in `spec/vhs/styles_spec.cr`.
  - Renderers: complete for the port's architecture. `draw.go` lives in
    `src/vhs/draw.cr` (pixel-level specs), the ffmpeg builders and command
    assembly in `src/vhs/ffmpeg_builder.cr` (argument-level specs for every
    stage and format), and `ffmpeg_renderer.cr` only spawns the commands.
    `png_renderer.cr` renders both frame layers (text + cursor) and has spec
    coverage. An end-to-end tape renders a correct 400x200 GIF.
  - Durations: `Vhs.parse_duration` implements Go's `time.ParseDuration` grammar
    (ns/us/µs/ms/s/m/h, fractions, multi-component, signs) and is the single path
    for `Sleep`, `Wait`, `Set TypingSpeed`, and `Set WaitTimeout`; the three
    hand-rolled parsers it replaced rejected `1m` and treated unitless numbers as
    milliseconds.
  - Frame capture: a tape's capture fiber is always stopped (an `ensure` covers
    every early return), and frames come from `canvas_to_image` on the xterm.js
    layers, so the configured framerate is actually reachable (a probe captured
    19 frames in 1.2s at 25fps).
  - Style plumbing: `StyleOptions` and `ScreenshotOptions` are classes, because
    upstream shares one `*StyleOptions` between `Options`, `Video`, and
    `Screenshot` and mutates screenshots through pointer receivers. Reference
    semantics means a `SET` is visible to every renderer without copying, which
    removed the old `Vhs.update_style` write-back helper and the class of bugs it
    existed for (style settings only reaching one copy, screenshot bookkeeping
    being written to a discarded copy).
  - VHS lifecycle: `Start`, `Setup`, `Record`, `ApplyLoopOffset`, and `Cleanup`
    are `ported` with specs (ttyd + browser come up, canvases are found, frames
    appear, pause/resume is honoured, loop offsets rename frames, cleanup removes
    the directories). `Render` is `ported` (missing-ffmpeg and output-less paths
    asserted).
  - Testing helpers: all four `testing.go` rows are `ported` — `Buffer` and
    `CurrentLine` evaluate xterm.js' buffer, and `SaveOutput` creates the file
    once, appends later calls, and writes the 80-character separator.
  - Record / screenshot / themes: upstream tests ported (8 `ported` test rows);
    screenshots are now deferred like upstream — `Screenshot` arms the next
    frame and `FFmpegRenderer.screenshot_commands` renders it.
  - CLI: every subcommand except `serve` is ported — the root command
    (`-o`, `-q`, `-p`, `-v`, `-h`, file/stdin), `record` (`-s/--shell`),
    `publish` (`-q`), `new`, `themes` (`--markdown`), and `validate` — dispatched
    on `args.first?` instead of through cobra. `-o` applies the outputs through
    an `EvaluatorOption` and `-p`/`VHS_PUBLISH=true` publishes the resulting
    GIF, both like upstream main.go. `new` writes the embedded demo tape with
    the output renamed, `themes` lists `sorted_theme_names` one per line (or a
    markdown list) on stderr like upstream's `log.Printf`, and `validate` parses
    without running, skipping unreadable files and reporting through
    `print_error`. `man` writes the same roff page mango-cobra produces
    (`spec/fixtures/vhs.1` is upstream's own output with the `help` and `serve`
    entries removed) and prints upstream's markdown manual unstyled on a
    terminal, since the port has no glamour. `serve` is not ported (see next
    up); nothing in `serve.go`, `man.go`, or `tty.go` can be a ledger row.
  - Recorder: `Vhs.record` starts the shell on a pty and prints the tape. The
    shell gets upstream's session and controlling terminal — `setsid` +
    `TIOCSCTTY` + the inherited window size — from the `vhs-record-shell`
    launcher (`src/vhs_record_shell.cr`), because that work belongs between fork
    and exec and Crystal's `Process` has no pre-exec hook; the tape watcher that
    inserts `Sleep` lines runs in a fiber that is stopped when the recording
    ends (upstream leaks its goroutine). Specs assert the pty's foreground
    process group, that `^C` interrupts the foreground command, and that the
    launcher applies the window size before the shell starts.
  - Publish: the SSH transport is the system `ssh` client (and `ssh-keygen` for
    the first key) rather than a linked SSH library, so `vhs publish` needs them
    on `PATH`; `-F /dev/null` keeps the user's ssh_config out of the picture and
    `StrictHostKeyChecking=accept-new` reproduces upstream's
    `hostKeyCallback`.
- **Scoping notes / gotchas:**
  - The ledger is a **regex** ledger. `PARITY_PARSER=tree-sitter` works here
    (toolchain `v0.3.4` is installed) but discovers 378 Go items instead of 248
    because it reports native kinds (`function`, `class`, `interface`). Treat a
    parser switch as a reviewed ID migration, not a config change.
  - Run the adversarial signoff as `PORT_PARSER=regex
    verify_parity_adversarial.sh . vendor/vhs go 'make test' 'go test ./...'`.
    Without `PORT_PARSER=regex` the script's `auto` mode probes tree-sitter and
    fails with ~130 "source items missing from inventory" lines, which is the
    parser mismatch above, not ledger debt.
  - The generated layer (`go_source_parity.tsv`, `go_test_parity.tsv`) was
    rebuilt with the canonical scripts: it now carries the `# kinds=` header and
    a `.metadata.json` sibling, and its statuses are always `missing`/`baseline`.
    Curated state lives **only** in `go_port_inventory.tsv`.
  - This checkout is on an exFAT volume: macOS writes AppleDouble `._*`
    sidecars next to every file. They break spec discovery and make git print
    `non-monotonic index .../._pack-*.idx`. Run `make sidecars` (every gate
    already depends on it).
  - `src/vhs_record_shell.cr` is a separate target, not part of the library
    (`src/vhs.cr` requires `./vhs/*`, which does not match it). Its specs build
    it into `temp/` when the source is newer than the last build, so
    `crystal spec` needs a compiler in `PATH` (or `$CRYSTAL`).
  - Never wrap a pty fd in a Crystal `IO` before handing it to a child: the
    `IO::FileDescriptor` initializer puts the fd in the event loop as
    non-blocking, and the shell inherits `O_NONBLOCK` on its stdio (`cat` exits
    immediately). `Term.set_winsize` therefore has a raw-fd overload for the
    launcher.
  - `term2` was removed from `shard.yml`: nothing required it, it has no
    pseudo-terminal support, and its only trace was a TODO. The dead `KEYMAP`
    rune table in `evaluator.cr` (superseded by `src/vhs/keys.cr`) went with it,
    and the lock lost three entries nothing referenced (`cml`, `easyclip`,
    `nucleoc`).
  - No shard provides pty allocation: `ansi` never touches `LibC`, `ultraviolet`
    only reads `TIOCGWINSZ` (through a fixed-arity `ioctl`) and keeps raw mode
    private to its TUI `Terminal`, and `bubbletea.cr` delegates to ultraviolet
    while owning the controlling terminal. `src/vhs/pty.cr` stands in for
    upstream's `creack/pty` + `golang.org/x/term` dependencies; `Term.terminal?`
    uses stdlib `IO::FileDescriptor#tty?` rather than binding `isatty` again.
  - `shard.override.yml` is required: `ultraviolet` (pinned) still depends on
    `docelic/terminfo`, which was deleted upstream; the override points at the
    maintained `dsisnero/terminfo` fork.
  - `Metrics/CyclomaticComplexity` is excluded for `src/vhs/evaluator.cr` only,
    because the dispatch mirrors upstream's Go switches case for case.
  - Reconciliation follows evidence, not hopeful naming: `ported` requires a
    spec that asserts upstream behavior, `partial` means some assertions exist
    with known gaps, `in_progress` means the implementation exists but nothing
    asserts it yet, and `intentional_divergence` is a deliberate surface
    difference listed below.
  - `crystal tool format` re-escapes heredoc contents: generating the upstream
    lexer tape with `<<-TAPE` (escape-processing) turned `/foo\/bar/` into
    `/foo/bar/` and silently changed the test input. Use `<<-'TAPE'` for input
    that must stay byte-identical, and re-check the content after formatting.
  - Specs write into `./temp`, so two suites running at once collide on the same
    files (the `Source` command spec fails intermittently). Run gates serially;
    the adversarial signoff runs a nested `make test`.
- **Last commit:** `29c64a4` port: start the tree-sitter ID migration
  (manifests, re-key tool, worksheet) — working tree clean at that commit.
- **Ledger:** 248 rows: 245 `ported`, 3 `intentional_divergence`, 0 `missing`.
  All 17 upstream test IDs are `ported`.
- **Gates:** `make lint` pass (50 files); `make test` `278 examples, 0
  failures`; `make inventory` pass (strict refs; 231 items tracked, 248 ledger
  rows: 245 `ported`, 0 `partial`, 0 `in_progress`, 0 `missing`, 3
  `intentional_divergence`); `PORT_PARSER=regex verify_parity_adversarial.sh .
  vendor/vhs go 'make test' 'go test ./...'` pass; `check_kind_vocabulary.py
  --scan go=vendor/vhs` no drops.

**Resuming the migration:** `git log --oneline -3` should show `29c64a4` on
`main`; `python3 scripts/tree_sitter_id_migration.py --check` re-prints the
lossless-re-key counts (231 curated, 145 unchanged, 86 kind-only, 147 new, 0
lost) and `--report` regenerates the worksheet. The tree-sitter manifests can be
regenerated with the skill script and `PORT_PARSER=tree-sitter`; committing them
means the reviewer needs no toolchain.

Keep this block accurate after every feature: the next session reads it first
(see `AGENTS.md` → **How to resume**).

## Phase 1 — Ledger truth

- [x] Reconcile `command.go` rows (41) against `src/vhs/evaluator.cr`
- [x] Reconcile `style.go` constants (21) against `src/vhs/evaluator.cr` and pin
      them with `spec/vhs/style_spec.cr`
- [x] Reconcile `error.go` (5) — port `LineNumber`, `Underline`,
      `ErrorColumnOffset`, `print_error`/`print_errors`, and wire the CLI to it
- [x] Reconcile `evaluator.go` (2) — port `EvaluatorOption`, accept options in
      `Vhs.evaluate`, drop the dead duplicate `VHS#evaluate`
- [x] Reconcile `token/token.go` (85) — full constant/keyword/classification
      tables in `spec/vhs/token_spec.cr`; dropped the non-upstream `Home`
      keyword
- [x] Reconcile `lexer/lexer.go` (3) and port both upstream lexer tests
- [x] Reconcile `parser/parser.go` (12) and port its six upstream tests
- [x] Reconcile `vhs.go` (13), `themes.go` (4), `screenshot.go` (3),
      `testing.go` (5), `record.go`, `shell.go` rows against the port's actual
      surface (the three `VHS` lifecycle methods stay `missing`)
- [x] Reconcile `draw.go` (11) by porting it to `src/vhs/draw.cr` (8 ported, 3
      intentional divergences for Go's image.Image interface artifacts)
- [x] Reconcile `ffmpeg.go` (16), `video.go` (6), `screenshot.go::MakeScreenshots`
      and wire the renderer end to end (two-stream capture, render in
      `Vhs.evaluate`, style propagation to the renderers)
- [ ] Regenerate `go_source_parity.tsv` and confirm `make inventory`

## Phase 2 — Upstream tests still unmapped

- [x] `lexer/lexer_test.go::TestNextToken`, `TestLexTapeFile`
- [x] `parser/parser_test.go` (`TestParser`, `TestParserErrors`,
      `TestParseCtrl`, `TestParseScreeenshot`, `TestParseSource`,
      `TestParseTapeFile`)
- [x] `token/token_test.go::TestToCamel`

## Phase 3 — Renderer parity

- [x] Port `draw.go` — border-radius mask, window bar (Colorful/Rings, mirrored),
      hex color parsing
- [x] Port `ffmpeg.go` `FilterComplexBuilder` (window bar, border radius,
      margin fill, GIF)
- [x] Port `ffmpeg.go` `StreamBuilder` (margin, bar, corner, mp4, webm)
- [x] Port `ffmpeg.go::calcTermDimensions` (asserted, no image fixture needed)
- [x] Reconcile `video.go` (6 rows) with `src/vhs/ffmpeg_builder.cr`
- [x] Wire the builders into `ffmpeg_renderer.cr` and switch the frame capture
      to text + cursor streams
- [x] Port `VHS#ApplyLoopOffset` and `VHS#Cleanup`; `VHS#Setup` is `partial`
      (frame-directory reset only)

## Phase 4 — CLI surfaces

- [x] `syntax.go` (`Highlight` + the evaluator's echo/warn/dimension checks)
- [x] `testing.go::DefaultTestOptions` (no `vhs test` command exists upstream)
- [x] `record.go::Record` (pty + raw mode in `src/vhs/pty.cr`) and
      `publish.go::Publish` (OpenSSH transport), plus the `record`/`publish`
      subcommands, `-o` output overrides, and the `-p` publish path
- [ ] `serve.go` / `tty.go` (server + tty handling, `serve_unix.go` first)
- [ ] `man.go`
- [ ] Evaluate `token/token.go` native tree-sitter migration as a separate
      reviewed branch

## Intentional divergences

- `ScreenshotOptions#frame_capture?`: Crystal predicate naming for the upstream
  `FrameCapture` field; behavior is identical.
- `InvalidSyntaxError#message`: Crystal spells Go's `Error()` method `message`,
  returning the same `parser: N error(s)` string.
- `Highlight.number?`/`time?` keep upstream's regexes, so a bare `1m` is not a
  time (the port matches that quirk rather than fixing it).
- `Output frames/`: upstream renames the temp frame directory to the raw
  argument (trailing slash), which fails silently, and the rename also fails
  across filesystems because the frame input lives in the system temp dir. The
  port trims the trailing slash so a same-filesystem output works; a
  cross-filesystem move still fails like upstream, since both ignore the error.
- `VHS#Cleanup`/`#Setup` retry directory removal: this checkout's exFAT volume
  creates and removes AppleDouble `._*` sidecars asynchronously, so a single
  `FileUtils.rm_rf` leaves entries behind.
- `Vhs.make_gif`/`make_mp4`/`make_webm` return the ffmpeg argument list (or nil)
  where upstream returns an `*exec.Cmd`; `FFmpegRenderer` spawns the process, and
  a failing invocation is logged rather than returned, matching upstream
  `Render`.
- `VHS#render` now runs inside `Vhs.evaluate` like upstream, so specs evaluate
  through `evaluate_without_render` (an `EvaluatorOption` that clears the outputs)
  to stay hermetic; the CLI path renders for real.
- `Vhs.record` reaches upstream's session/controlling-terminal setup through a
  separate launcher program (`bin/vhs-record-shell`, built by `make build` or by
  `shards build`) instead of `syscall.SysProcAttr{Setsid, Setctty}` in the child:
  Crystal's `Process` has no pre-exec hook and does not bind `setsid` or
  `TIOCSCTTY`. The launcher `exec`s the shell, so the recorded pid and exit
  status stay the shell's. `Pty.start` finds it via `VHS_RECORD_HELPER`, next to
  the running binary, or on `PATH`.
- The window size travels through that launcher (creack/pty's `StartWithSize`
  shape) rather than through `pty.InheritSize` after the start; the ioctl and its
  effect are the same, and the shell starts with the size already applied.
- `Vhs.record` stops the tape watcher when a recording ends, where upstream
  leaks the goroutine because the process exits immediately; the inserted `Sleep`
  lines are the same. Its shell and IO parameters exist because cobra hands
  upstream globals, and they let specs drive a real recording.
- `LibC.ioctl` is declared variadic in `src/vhs/pty.cr`: with a fixed prototype
  the arm64 macOS ABI passes the argument pointer where `va_arg` never looks, so
  every terminal-size request silently succeeded without changing anything.
- `vhs serve` is not ported. Upstream runs an SSH server (charmbracelet/wish)
  that streams a tape's GIF back over the session; Crystal has no SSH server in
  std, and the available bindings are a native-libssh dependency from an
  experimental shard. `src/vhs/pty.cr`-style hand-rolling is not on the table for
  SSH, so this is recorded as a divergence rather than pending work. Nothing else
  in the CLI depends on it.
- `vhs man` differs in three ways, all because the port has no cobra/mango/glamour:
  the page is written by `src/vhs/man.cr` to mango's exact output (`vhs help`'s
  and `vhs serve`'s COMMANDS entries are absent, since those commands do not
  exist here), and the terminal branch prints the markdown manual without
  glamour's styling. `spec/fixtures/vhs.1` pins the roff byte for byte.
- `Vhs.publish` shells out to the system `ssh`/`ssh-keygen` instead of linking
  libssh2. Same key file, `known_hosts`, host-key policy, and GIF-on-stdin
  exchange; `-F /dev/null` stands in for upstream's config-less SSH client.
- `Vhs::Pty::Session#close` only closes the master. Upstream never waits for the
  recorded shell either, and on macOS closing the master does not wake a blocked
  slave reader, so waiting there would hang.
- `Draw::Circle`/`Rectangle`/`RoundedRectangle` expose `alpha_at`/`bounds`
  instead of Go's `image.Image` interface (`At`/`Bounds`/`ColorModel`), so the
  three `ColorModel` rows are `intentional_divergence`. The port composites the
  same masks directly rather than through `image/draw`, which is equivalent for
  these opaque sources and is asserted pixel-by-pixel.
- `Parser::Command#to_s` prints the args when `options` is empty, where
  upstream's `Command.String` formats two type/options fields and drops them
  (its empty-options branch is `fmt.Sprintf("%s %s", c.Type, c.Options)`).
  Everything else about the rendering matches, including the unconditional
  ToCamel of the token name.
- `Vhs::Token::Type` is a `Symbol` alias where upstream's `Type` is a string
  type. Values match one-for-one, so this shows up only in string construction
  and in `Type.String`, which becomes `Token.to_human_readable` because a Symbol
  cannot override `to_s`.
- The port's keyword table has no `Home` entry: upstream defines a `HOME` token
  (used by `record.go` and `IsCommand`) but never maps the bare word, so `Home`
  in a tape is a `STRING` identifier that the parser rejects — the Crystal table
  had added the mapping and now matches upstream.
- `Vhs.evaluate` needs two overloads (`evaluate(tape, output)` and
  `evaluate(tape, output, *opts : EvaluatorOption)`) because a Crystal typed
  splat parameter requires at least one argument; upstream's variadic call shape
  is otherwise preserved. `context.Context` has no Crystal counterpart and is
  omitted.
- `Vhs.print_error` guards the tape line lookup (`lines[line - 1]?`) where
  upstream panics on an out-of-range line number; the printed gutter is
  identical for valid lines.
- `src/vhs/evaluator.cr` keeps upstream's flat command dispatch (high cyclomatic
  complexity) instead of splitting into helpers, so divergence from
  `vendor/vhs/command.go` stays visible. Ameba excludes that file for the rule.
- `shard.override.yml` redirects the `terminfo` dependency to a fork; the pinned
  upstream repository no longer exists.
