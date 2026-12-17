# ADR: Table output by default, and errors in JSON

**Date:** 2026-12-17
**Status:** Accepted. Supersedes the default chosen in SC-2300 (PR #9, version 2.0.0)
**Story:** [SC-9507](https://app.shortcut.com/ubiops/story/9507)

## Context

Version 2.0.0 made the `machine` JSON envelope the default so that scripts and AI agents could parse every
command. In practice:

- A person who runs `ubidots devices list` gets one long line of JSON. Other CLIs, such as Sentry's, print a
  table and give JSON on request.
- `--format json` was not always JSON. Errors and success messages were styled text on stdout, so `| jq` failed
  with a parse error instead of showing the real one.
- Errors raised before a command chose its formatter ignored the format: wrong options, invalid profiles,
  expired sessions and network failures.

## Decision

### Format

1. The default is `table`, also when the output is a pipe. The output of a command does not change with where
   it runs.
2. JSON is requested with `--format json` or its shortcut `--json`. Using `--json` with another `--format` is a
   usage error.
3. `machine` stays available with the same envelope.
4. The order from SC-2300 stays: option, `UBIDOTS_OUTPUT_FORMAT`, profile, default.
5. New profiles do not store a format. A profile that has one keeps it, because the CLI cannot tell whether the
   user chose it, and changing it would break scripts without notice.

### Errors

| Format | Where | Shape |
|---|---|---|
| `table` | stderr | `> [ERROR]: message` and an optional hint |
| `json` | stderr, stdout stays empty | `{"error": {...}}` |
| `machine` | stdout | The envelope, with `status: "error"` |

`json` and `machine` share the same error object. Every key is always present:

| Key | Content |
|---|---|
| `type` | Name of the exception |
| `message` | What happened, for a person |
| `hint` | What to do next, or `null` |
| `status_code` | HTTP status when the API answered with an error, or `null` |
| `details` | JSON body of that answer, or `null` |

- In `json`, stdout carries only data. A script checks the exit code and reads stderr if it failed.
- In `machine`, errors stay on stdout because its contract is one envelope per command in one place.
- Exit codes do not depend on the format: `0` success, `1` the operation failed, `2` wrong usage. The codes that
  some commands already had stay the same, such as `4` in `organizations` when it does not exist.
- The request and its headers are never part of the error, so tokens do not leak.
- In `json` and `machine`, an unexpected exception is reported as an error object. In `table` it keeps its
  traceback.

## Consequences

**Positive:**

- People can read the output without any option.
- `ubidots ... --json | jq` either works or shows the real error.
- One place, `cli/commons/output.py`, defines the error contract.

**Negative / trade-offs:**

- It is a breaking change, released as 3.0.0. Scripts without a format in their profile must set it.
- Existing users keep `machine` until they delete `output_format` from their profile.
- Usage errors and errors while loading the profile happen before the profile is read, so they only follow the
  option and the environment variable.
- `login` and `logout` are interactive and stay in text.

## Alternatives considered

- **Table in a terminal and JSON in a pipe.** Scripts would need no option, but the same command would give
  different output depending on where it runs.
- **Reset the format of existing profiles.** Everyone would see tables, but scripts that use those profiles
  would break.
- **JSON errors on stdout.** One stream to read, but `| jq '.[].id'` would receive an object it does not expect.
- **Drop `machine`.** One format less, but it breaks every integration built since 2.0.0.
