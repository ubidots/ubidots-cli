import json
import sys
from typing import Annotated
from typing import no_type_check

import typer

from cli.commons.decorators import add_json_option
from cli.commons.decorators import add_pagination_options
from cli.commons.enums import OutputFormatFieldsEnum
from cli.commons.formatters import resolve_formatter
from cli.commons.utils import exit_with_error_message
from cli.config.helpers import get_configuration
from cli.organizations import handlers
from cli.organizations.constants import FIELDS_ORG_HELP_TEXT
from cli.organizations.constants import FIELDS_ORG_LIST_DEFAULT

app = typer.Typer(help="Organization management and operations.")


def _org_key(org_id: str | None, label: str | None) -> str:
    return org_id if org_id is not None else f"~{label}"


@app.command(name="list", short_help="Lists all available organizations.")
@add_json_option()
@add_pagination_options()
@no_type_check
def list_organizations(
    profile: Annotated[
        str,
        typer.Option(help="Name of the profile to use for remote server communication."),
    ] = "",
    fields: Annotated[
        str,
        typer.Option(help=FIELDS_ORG_HELP_TEXT),
    ] = FIELDS_ORG_LIST_DEFAULT,
    page_size: int | None = None,
    page: int | None = None,
    output_format: Annotated[
        OutputFormatFieldsEnum | None,
        typer.Option("--format"),
    ] = None,
):
    active_config = get_configuration(profile=profile)
    formatter = resolve_formatter(flag=output_format, active_config=active_config, command="organizations list")
    handlers.list_organizations(
        active_config=active_config,
        fields=fields,
        page_size=page_size,
        page=page,
        formatter=formatter,
    )


@app.command(name="get", short_help="Retrieves a specific organization by id or label.")
@add_json_option()
@no_type_check
def get_organization(
    org_id: Annotated[
        str | None,
        typer.Option("--id", help="Unique identifier for the organization.", show_default=False),
    ] = None,
    label: Annotated[
        str | None,
        typer.Option(help="Descriptive label identifier for the organization.", show_default=False),
    ] = None,
    profile: Annotated[
        str,
        typer.Option(help="Name of the profile to use for remote server communication."),
    ] = "",
    output_format: Annotated[
        OutputFormatFieldsEnum | None,
        typer.Option("--format"),
    ] = None,
):
    if org_id is not None and label is not None:
        exit_with_error_message(typer.BadParameter("flags --id and --label are mutually exclusive."))
    if org_id is None and label is None:
        exit_with_error_message(typer.BadParameter("provide --id or --label."))

    org_key = _org_key(org_id, label)
    active_config = get_configuration(profile=profile)
    formatter = resolve_formatter(flag=output_format, active_config=active_config, command="organizations get")
    handlers.get_organization(
        org_id=org_key,
        active_config=active_config,
        formatter=formatter,
    )


@app.command(name="create", short_help="Creates a new organization.")
@add_json_option()
def create_organization(
    name: Annotated[
        str | None,
        typer.Option(help="Name for the new organization.", show_default=False),
    ] = None,
    profile: Annotated[
        str,
        typer.Option(help="Name of the profile to use for remote server communication."),
    ] = "",
    output_format: Annotated[
        OutputFormatFieldsEnum | None,
        typer.Option("--format"),
    ] = None,
):
    if not name:
        exit_with_error_message(typer.BadParameter("flag --name is required."))

    active_config = get_configuration(profile=profile)
    formatter = resolve_formatter(flag=output_format, active_config=active_config, command="organizations create")
    handlers.create_organization(
        name=name,
        active_config=active_config,
        formatter=formatter,
    )


@app.command(name="update", short_help="Updates an existing organization.")
@add_json_option()
def update_organization(
    org_id: Annotated[
        str,
        typer.Option("--id", help="Unique identifier for the organization.", show_default=False),
    ],
    name: Annotated[
        str | None,
        typer.Option(help="New name for the organization.", show_default=False),
    ] = None,
    label: Annotated[
        str | None,
        typer.Option(help="New API label for the organization.", show_default=False),
    ] = None,
    description: Annotated[
        str | None,
        typer.Option(help="New description for the organization.", show_default=False),
    ] = None,
    is_active: Annotated[
        bool | None,
        typer.Option("--is-active/--no-is-active", help="Set the organization active status.", show_default=False),
    ] = None,
    app_key: Annotated[
        str | None,
        typer.Option(
            "--app-key", help="Key of the app to associate with the organization (id or label).", show_default=False
        ),
    ] = None,
    properties: Annotated[
        str | None,
        typer.Option(
            help='JSON object of arbitrary key-value properties, e.g. \'{"key": "value"}\'.', show_default=False
        ),
    ] = None,
    profile: Annotated[
        str,
        typer.Option(help="Name of the profile to use for remote server communication."),
    ] = "",
    output_format: Annotated[
        OutputFormatFieldsEnum | None,
        typer.Option("--format"),
    ] = None,
):
    if all(v is None for v in [name, label, description, is_active, app_key, properties]):
        exit_with_error_message(typer.BadParameter("at least one field to update must be provided."))

    parsed_properties: dict | None = None
    if properties is not None:
        try:
            parsed_properties = json.loads(properties)
            if not isinstance(parsed_properties, dict):
                raise ValueError
        except (json.JSONDecodeError, ValueError):
            exit_with_error_message(typer.BadParameter("--properties must be a valid JSON object."))

    active_config = get_configuration(profile=profile)
    formatter = resolve_formatter(flag=output_format, active_config=active_config, command="organizations update")
    handlers.update_organization(
        org_id=org_id,
        name=name,
        label=label,
        description=description,
        is_active=is_active,
        app_key=app_key,
        properties=parsed_properties,
        active_config=active_config,
        formatter=formatter,
    )


@app.command(name="delete", short_help="Deletes an organization.")
@add_json_option()
def delete_organization(
    org_id: Annotated[
        str,
        typer.Option("--id", help="Unique identifier for the organization.", show_default=False),
    ],
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip confirmation prompt."),
    ] = False,
    profile: Annotated[
        str,
        typer.Option(help="Name of the profile to use for remote server communication."),
    ] = "",
    output_format: Annotated[
        OutputFormatFieldsEnum | None,
        typer.Option("--format"),
    ] = None,
):
    if not yes:
        if not sys.stdin.isatty():
            exit_with_error_message(typer.BadParameter("Use --yes to confirm deletion in non-interactive mode."))
        confirmed = typer.confirm(f"Delete organization {org_id}?", default=False)
        if not confirmed:
            typer.echo("Aborted.", err=True)
            raise typer.Exit(0)

    active_config = get_configuration(profile=profile)
    formatter = resolve_formatter(flag=output_format, active_config=active_config, command="organizations delete")
    handlers.delete_organization(
        org_id=org_id,
        active_config=active_config,
        formatter=formatter,
    )
