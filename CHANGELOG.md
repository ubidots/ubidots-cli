# Changelog

## [3.0.0] - Unreleased

### 🔄 Breaking Changes

- **Default output is now a table.** It replaces the `machine` default from 2.0.0. Profiles that already
  have `output_format` keep it: 2.x wrote `output_format: machine` in every profile, so delete that line
  from `~/.ubidots_cli/profiles/<name>.yaml` to get tables. Commands that do not read a profile
  (`config`, `functions dev`, `pages dev`, `apps menu default`) use tables unless you pass `--format` or
  set `UBIDOTS_OUTPUT_FORMAT`. Scripts should set the format explicitly. Closes SC-9507.
- **`--format json` prints only JSON.** Success messages are now `{"message": ...}` on stdout, and errors are
  `{"error": {...}}` on stderr with stdout empty. Before, both were styled text on stdout.
- **Text errors go to stderr** in the `table` format.
- `error.message` holds the message from the API instead of the raw response body. The body is in
  `error.details`, and the HTTP status in `error.status_code`.
- `apps` commands and `whoami` honor `UBIDOTS_OUTPUT_FORMAT` and the profile format.
- `pages dev logs` exits with `1` when there is no log file.
- **Python 3.12 or later is required.** The package declared 3.9, but the code already used 3.12 syntax.

### ✨ Added

- `--json`, a shortcut for `--format json`, in every command that has `--format`.
- Usage errors, network failures and invalid profiles follow the requested format.
- `apps menu set` and `apps menu reset` accept `--format`.
- `functions run`, `functions logs`, `functions dev logs`, `pull`, `add` and `pages dev clean` return data in
  `json` and `machine`.
- An empty table reports "No results found." on stderr.

### 🐛 Bug Fixes

- `--help` no longer fails on new installations. `typer` 0.15 does not work with `click` 8.2 or later, and the
  package allowed that combination.

### 📦 Dependencies

- Updated every dependency to its latest release, including `typer` 0.29, `httpx` 0.29, `rich` 15, `lxml` 6 and
  `podman` 5.
- Removed the ones that were not used: `click`, `croniter`, `inquirerpy`, `psutil`, `tomli` and `tomli-w`.

## [2.1.2]

### ✨ Added

- `ubidots login`, `ubidots logout`, `ubidots whoami` commands for OAuth2 (PKCE +
  loopback callback + transparent token refresh + JWKS JWT decode). Closes SC-1701.

### 🐛 Bug Fixes

- `ubidots functions push --yes` / `-y` no longer asks for overwrite confirmation when the
  function already exists remotely, so non-interactive runs (CI, scripts) no longer abort.
  Closes SC-7390.

## [2.0.0] - 2026-05-04

### 🔄 Breaking Changes

- **Default output is now machine-readable JSON.** Every command emits a single JSON envelope on
  stdout instead of human-styled text. Scripts that parsed colored output (`> [DONE]:` /
  `> [ERROR]:` lines, ANSI tables) will need updates. Pass `--format table` to restore the
  human-friendly Rich table output, or `--format json` for raw JSON results.
- Default value of `output_format` in new profile YAML files is `machine`.
- **Existing profile YAMLs need a one-line migration.** Profiles created by 1.x do not have an
  `output_format` field and will fail validation on first 2.0 run with
  `ProfileConfigMissingFieldsError`. Two ways to fix:
  - Re-run `ubidots config --no-interactive --profile <name> --token <existing-token>` to
    rewrite the profile file with the new field, or
  - Open `~/.ubidots_cli/profiles/<name>.yaml` and add `output_format: machine` (or `table`
    / `json`).

### ✨ New Features

#### **Output formatting (SC-2300)**

- Added `--format machine` (new default) which emits a single JSON envelope per command:
  ```json
  {
    "status": "success",
    "command": "<subcommand path>",
    "data": {...} | [...] | null,
    "error": null,
    "meta": {"exit_code": 0, "timestamp": "<ISO 8601>"}
  }
  ```
  Errors emit `status: "error"` with `error.type` and `error.message`. No ANSI codes.
- Existing `--format json` and `--format table` continue to work unchanged.
- Format is resolved with priority: `--format` flag > `UBIDOTS_OUTPUT_FORMAT` env var
  > profile-level `output_format` setting > built-in default (`machine`).
- `Pipeline` now accepts `formatter` and `result_keys`; success/error messages from local dev
  commands (e.g. `functions dev start`, `pages dev logs`) flow through the formatter.

#### **Architecture**

- New `cli/commons/formatters.py` with an `OutputFormatter` ABC, `HumanOutputFormatter`,
  `MachineOutputFormatter`, and `resolve_formatter(flag, active_config, command)`.
- `ProfileConfigModel` gained an `output_format` field (default `machine`).

## [1.0.0] - 2026-03-18

### 🔄 Breaking Changes

#### **Functions**

- **Runtime strings are now API-driven**: The `--runtime` option in `ubidots functions dev add`
  no longer accepts a fixed enum. It now accepts any runtime identifier returned by your
  account's API (e.g. `python3.12`, `nodejs20.x`). Previously only a fixed set of values were
  accepted.
- **Local dev commands moved under `functions dev`**: Commands for local UbiFunction development
  are now organized under the `ubidots functions dev` subgroup (e.g. `ubidots functions dev
  start`, `ubidots functions dev logs`). The legacy top-level aliases (`ubidots functions start`,
  `ubidots functions init`) are deprecated.
- **Remote logs command restructured**: `ubidots functions logs` is now a dedicated remote-only
  command that accepts an optional function ID argument and `--tail`/`-n`. The previous
  `--remote` flag approach is replaced by this top-level command.

### ✨ New Features

#### **Pages Module (new)**

- Added full `ubidots pages` command group for managing Ubidots custom dashboard pages
- Remote CRUD: `add`, `get`, `update`, `delete`, `list`, `push`, `pull`
- Added `ubidots pages update` command — rename a remote page by `--id` or `--label` using `--new-name`
- Added local development environment via `ubidots pages dev` subgroup: `add`, `start`, `stop`,
  `restart`, `status`, `list`, `logs`
- Added `ubidots pages dev logs` command — stream or tail local page server container logs with
  `--follow`/`-f` and `--tail N`/`-n N`
- Page names with spaces are fully supported — sanitized to hyphens in container names and URLs

#### **Functions**

- Added `--tail N` / `-n N` option to `ubidots functions logs` (remote) to limit the number of log entries shown
- Exposed `--timeout` option in `ubidots functions dev add` — previously functional but hidden from `--help`
- Added `ubidots functions dev clean` command to clean up the local dev environment
- Added `--help` section grouping: commands are now organized into **Cloud Commands** and **Sync Commands** panels
- Runtime validation error in `ubidots functions dev add` now lists all runtimes available for the configured profile
- Added support for modern Python runtimes (e.g. `python3.12`, `python3.13`) via API-driven
  runtime strings — no CLI upgrade required when Ubidots adds new runtimes

#### **Python Support**

- Added Python 3.13 and 3.14 support (version constraint expanded from `<3.13` to `<3.15`)
- Upgraded `typer` from `^0.12.0` to `^0.15.0` for compatibility with click 8.3.x on newer Python versions
- Added `py313` to tox test matrix

### 🐛 Bug Fixes

#### **Functions**

- Fixed `functions dev start` failing on macOS — internal Docker container IP replaced with `127.0.0.1` for host accessibility
- Fixed `permission denied` error when stopping a Node.js function on macOS — `node_modules`
  (created as root inside the container) is now removed via Docker exec instead of the host
  filesystem
- Improved error message when running `functions` commands outside a function directory

#### **Pages**

- Fixed `pages dev start` failing with "Invalid container name" for page names containing spaces
- Fixed page URL and `PAGE_NAME` environment variable inside the container when the page name contains spaces
- Fixed `pages push` crashing for locally-created pages that have no remote ID yet
- Fixed `pages dev logs --follow` timing out after 60 seconds — log output now streams correctly
- Fixed `flask-pages-manager` container failing to start due to permission errors — container
  now starts as root with dependencies pre-installed
- Improved error message when running `pages` commands outside a page directory

### 🔒 Security

- Removed excessive Docker privileges from the pages engine `Dockerfile`

## [0.2.0] - 2025-01-27

### 🔄 Breaking Changes

#### **Functions Commands**

- **REMOVED**: `ubidots functions new`
- **REPLACED WITH**: `ubidots functions init`
  ```bash
  # OLD (no longer works)
  ubidots functions new my-function --language python

  # NEW
  ubidots functions init my-function --language python
  ```

- **NEW CAPABILITY**: `init` can now pull from remote
  ```bash
  # Pull existing function from remote
  ubidots functions init --remote-id 67ef05f2c9917a07b8f04519
  ```

#### **Configuration Changes**

- **CHANGED**: Profile storage location moved from single config file to individual profile files
- **OLD**: `~/.ubidots_cli/config.yaml` (single file)
- **NEW**: `~/.ubidots_cli/profiles/<profile-name>.yaml` (one file per profile)
- **MIGRATION**: Automatic - existing configs migrated on first use

### ✨ New Features

#### **Global Profile Support**

All remote commands now support `--profile` option:

```bash
# Use specific profile for any command
ubidots devices list --profile production
ubidots variables get --id 123 --profile staging
ubidots functions push --profile development
```

#### **Enhanced Configuration**

```bash
# Set default profile
ubidots config --default myprofile

# Create profile non-interactively
ubidots config --no-interactive --profile prod --token xxx --domain https://api.ubidots.com

# Create profile interactively (default behavior)
ubidots config
```

### 🐛 Bug Fixes

#### **Functions**

- Fixed: `pull` command creating nested directories instead of extracting to current directory
- Fixed: `init` command now prevents running inside existing function directories
- Fixed: Better error messages when stopping non-running functions
- Fixed: Remote function operations (add/pull) throwing errors

#### **Variables**

- Fixed: Synthetic variable creation and update operations
- Fixed: Variable validation and error handling

#### **General**

- Fixed: `--page` and `--page-size` parameter descriptions were swapped in list commands
- Fixed: Profile validation and error reporting

### 📚 Documentation

- **Complete README rewrite**: Added comprehensive examples and usage patterns for all commands
- **Better help text**: Improved command descriptions and parameter explanations
- **Profile documentation**: Complete guide for multi-environment workflows
