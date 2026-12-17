import json
import os
from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC
from datetime import datetime
from typing import Any
from typing import NoReturn

import httpx
import typer

from cli.commons.enums import MessageColorEnum
from cli.commons.enums import OutputFormatFieldsEnum

OUTPUT_FORMAT_ENV_VAR = "UBIDOTS_OUTPUT_FORMAT"
NETWORK_HINT = "Check your network connection and the 'api_domain' of your profile."
ABORTED_MESSAGE = "Aborted."


@dataclass
class OutputSession:
    format: OutputFormatFieldsEnum
    command: str = ""


_session: ContextVar[OutputSession | None] = ContextVar("output_session", default=None)


@contextmanager
def output_session(format: OutputFormatFieldsEnum, command: str) -> Generator[OutputSession]:
    session = OutputSession(format=format, command=command)
    token = _session.set(session)
    try:
        yield session
    finally:
        _session.reset(token)


def update_session(format: OutputFormatFieldsEnum, command: str) -> None:
    session = _session.get()
    if session is not None:
        session.format = format
        session.command = command


def _parse_format(value: str) -> OutputFormatFieldsEnum | None:
    try:
        return OutputFormatFieldsEnum(value)
    except ValueError:
        return None


def format_from_env() -> OutputFormatFieldsEnum | None:
    return _parse_format(os.environ.get(OUTPUT_FORMAT_ENV_VAR, ""))


def format_from_args(args: list[str]) -> OutputFormatFieldsEnum | None:
    for position, arg in enumerate(args):
        if arg == "--":
            return None
        if arg == "--json":
            return OutputFormatFieldsEnum.JSON
        if arg == "--format" and position + 1 < len(args):
            return _parse_format(args[position + 1])
        if arg.startswith("--format="):
            return _parse_format(arg.removeprefix("--format="))
    return None


def requested_format(args: list[str]) -> OutputFormatFieldsEnum:
    return format_from_args(args) or format_from_env() or OutputFormatFieldsEnum.get_default_format()


def build_envelope(command: str, data: Any = None, error: dict | None = None, exit_code: int = 0) -> dict:
    return {
        "status": "success" if error is None else "error",
        "command": command,
        "data": data,
        "error": error,
        "meta": {"exit_code": exit_code, "timestamp": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")},
    }


def _response_details(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return None


def _response_message(response: httpx.Response, details: Any) -> str:
    if details is None:
        return f"HTTP {response.status_code} {response.reason_phrase}".strip()
    if isinstance(details, dict):
        for key in ("detail", "message"):
            if isinstance(details.get(key), str):
                return details[key]
    return json.dumps(details)


def _exception_message(exception: BaseException) -> str:
    format_message = getattr(exception, "format_message", None)
    message = format_message() if callable(format_message) else str(exception)
    if message:
        return message
    return ABORTED_MESSAGE if isinstance(exception, typer.Abort) else type(exception).__name__


def build_error(exception: BaseException, message: str = "", hint: str | None = None) -> dict:
    status_code = None
    details = None
    if isinstance(exception, httpx.HTTPStatusError):
        status_code = exception.response.status_code
        details = _response_details(exception.response)
        message = message or _response_message(exception.response, details)
    if isinstance(exception, httpx.TransportError):
        hint = hint or NETWORK_HINT
    return {
        "type": type(exception).__name__,
        "message": message or _exception_message(exception),
        "hint": hint or None,
        "status_code": status_code,
        "details": details,
    }


def _echo_text_error(error: dict) -> None:
    typer.echo(
        typer.style(text=f"\n> [ERROR]: {error['message']}\n", fg=MessageColorEnum.ERROR, bold=True),
        err=True,
    )
    if error["hint"]:
        typer.echo(
            typer.style(text=f"[HINT]: {error['hint']}\n", fg=MessageColorEnum.HINT, bold=True),
            err=True,
        )


def exit_with_error(
    exception: BaseException,
    message: str = "",
    hint: str | None = None,
    exit_code: int = 1,
    format: OutputFormatFieldsEnum | None = None,
    command: str | None = None,
) -> NoReturn:
    session = _session.get() or OutputSession(format=OutputFormatFieldsEnum.get_default_format())
    effective_format = format or session.format
    error = build_error(exception=exception, message=message, hint=hint)
    if effective_format == OutputFormatFieldsEnum.MACHINE:
        envelope = build_envelope(
            command=session.command if command is None else command, error=error, exit_code=exit_code
        )
        typer.echo(json.dumps(envelope))
    elif effective_format == OutputFormatFieldsEnum.JSON:
        typer.echo(json.dumps({"error": error}), err=True)
    else:
        _echo_text_error(error)
    raise typer.Exit(exit_code) from exception
