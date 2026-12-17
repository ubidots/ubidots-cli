from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import httpx
import typer

from cli.apps import handlers
from cli.apps.enums import MenuAlignmentEnum
from cli.apps.enums import MenuModeEnum
from cli.apps.validators import read_bundled_default_menu
from cli.apps.validators import read_bundled_dtd
from cli.apps.validators import validate_menu_xml

if TYPE_CHECKING:
    from cli.apps.models import SetMenuPayload
    from cli.commons.formatters import OutputFormatter
    from cli.config.models import ProfileConfigModel


def _exit_on_http_error(response: httpx.Response, formatter: OutputFormatter) -> None:
    if response.is_success:
        return
    formatter.emit_error(
        httpx.HTTPStatusError(
            message=f"HTTP {response.status_code} {response.reason_phrase}",
            request=response.request,
            response=response,
        )
    )


def list_apps_cmd(
    active_config: ProfileConfigModel,
    fields: str,
    filter: str | None,
    sort_by: str | None,
    page_size: int | None,
    page: int | None,
    formatter: OutputFormatter,
):
    response = handlers.list_apps(
        active_config=active_config,
        fields=fields,
        filter=filter,
        sort_by=sort_by,
        page_size=page_size,
        page=page,
    )
    _exit_on_http_error(response, formatter)
    formatter.emit_results(response.json().get("results", []))


def get_menu_cmd(
    active_config: ProfileConfigModel,
    app_key: str,
    formatter: OutputFormatter,
    output: str,
):
    response = handlers.get_menu(active_config=active_config, app_key=app_key)
    _exit_on_http_error(response, formatter)
    body = response.json()

    if output:
        content = json.dumps(body, indent=2) if formatter.structured else body.get("menuXml", "")
        try:
            Path(output).write_text(content, encoding="utf-8")
        except OSError as e:
            msg = f"Cannot write to '{output}': {e}"
            raise typer.BadParameter(msg) from e
        formatter.emit_success(f"Menu written to '{output}'.")

    if formatter.structured:
        formatter.emit_results(body)
    else:
        typer.echo(body.get("menuXml", ""))


def _read_menu_xml(file_path: str) -> str:
    if file_path == "-":
        return sys.stdin.read()
    path = Path(file_path)
    if not path.is_file():
        msg = f"File '{file_path}' not found."
        raise typer.BadParameter(msg)
    try:
        return path.read_text(encoding="utf-8")
    except OSError as e:
        msg = f"Unable to read '{file_path}': {e}"
        raise typer.BadParameter(msg) from e


def set_menu_cmd(
    active_config: ProfileConfigModel,
    app_key: str,
    file: str,
    alignment: MenuAlignmentEnum,
    mode: MenuModeEnum,
    formatter: OutputFormatter,
):
    xml = _read_menu_xml(file)
    validate_menu_xml(xml)
    payload: SetMenuPayload = {
        "menuMode": mode,
        "menuXml": xml,
        "menuAlignment": alignment,
    }
    response = handlers.set_menu(
        active_config=active_config,
        app_key=app_key,
        payload=payload,
    )
    _exit_on_http_error(response, formatter)
    formatter.emit_success(f"Menu updated for app '{app_key}'.")


def reset_menu_cmd(
    active_config: ProfileConfigModel,
    app_key: str,
    yes: bool,
    formatter: OutputFormatter,
):
    if not yes:
        typer.confirm(
            f"This deletes the custom menu for '{app_key}' and reverts to the platform default. Continue?",
            abort=True,
        )
    response = handlers.reset_menu(active_config=active_config, app_key=app_key)
    _exit_on_http_error(response, formatter)
    formatter.emit_success(f"Menu reset for app '{app_key}'.")


def default_menu_cmd(formatter: OutputFormatter):
    menu_xml = read_bundled_default_menu()
    if formatter.structured:
        body = {
            "menuMode": "default",
            "menuXml": menu_xml,
            "menuAlignment": "left",
        }
        formatter.emit_results(body)
    else:
        typer.echo(menu_xml)


def print_schema_cmd():
    typer.echo(read_bundled_dtd())
