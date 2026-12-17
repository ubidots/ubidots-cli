import inspect
from collections.abc import Callable
from functools import wraps
from typing import Annotated
from typing import Any

import typer

from cli.commons.enums import EntityNameEnum
from cli.commons.enums import OutputFormatFieldsEnum

FORMAT_CONFLICT_MESSAGE = "Use either '--json' or '--format', not both."


def _annotate_options(command_func: Callable[..., Any], **options: Any) -> Callable[..., Any]:
    @wraps(command_func)
    def wrapper(*args, **kwargs):
        return command_func(*args, **kwargs)

    signature = inspect.signature(command_func, eval_str=True)
    parameters = [
        parameter.replace(annotation=options.get(name, parameter.annotation))
        for name, parameter in signature.parameters.items()
    ]
    wrapper.__signature__ = signature.replace(parameters=parameters)  # type: ignore[attr-defined]
    return wrapper


def simple_lookup_key(entity_name: str):
    def decorator(command_func):
        id_help_suffix = (
            "If both id and label are provided, the id takes precedence."
            if entity_name != EntityNameEnum.VARIABLE
            else ""
        )
        label_help_suffix = "Ignored if id is provided." if entity_name != EntityNameEnum.VARIABLE else ""

        id_help = f"Unique **identifier** for the {entity_name}. {id_help_suffix}"
        label_help = f"Descriptive label **identifier** for the {entity_name}. {label_help_suffix}"

        return _annotate_options(
            command_func,
            id=Annotated[str, typer.Option(help=id_help, show_default=False)],
            label=Annotated[str, typer.Option(help=label_help, show_default=False)],
        )

    return decorator


def add_verbose_option():
    def decorator(command_func):
        return _annotate_options(
            command_func,
            verbose=Annotated[bool, typer.Option("--verbose", "-v", help="Enable verbose output.")],
        )

    return decorator


def add_pagination_options():
    def decorator(command_func):
        return _annotate_options(
            command_func,
            page_size=Annotated[
                int,
                typer.Option(help="Defines how many items per page are retrieved.", show_default=False),
            ],
            page=Annotated[
                int,
                typer.Option(help="Defines the page number to be retrieved.", show_default=False),
            ],
        )

    return decorator


def add_sort_by_option():
    def decorator(command_func):
        return _annotate_options(
            command_func,
            sort_by=Annotated[
                str,
                typer.Option(help="Attribute to sort the result set by.", show_default=False),
            ],
        )

    return decorator


def add_filter_option():
    def decorator(command_func):
        return _annotate_options(
            command_func,
            filter=Annotated[
                str,
                typer.Option(
                    help=(
                        "Filter results by attributes. "
                        "e.g. 'key1=val1&key2__in=val20,val21' or key1=val1\\&key2__in=val20,val21"
                    ),
                    show_default=False,
                ),
            ],
        )

    return decorator


def add_json_option():
    def decorator(command_func):
        @wraps(command_func)
        def wrapper(*args, json_output: bool = False, **kwargs):
            if json_output:
                if kwargs.get("output_format") not in {None, OutputFormatFieldsEnum.JSON}:
                    raise typer.BadParameter(FORMAT_CONFLICT_MESSAGE)
                kwargs["output_format"] = OutputFormatFieldsEnum.JSON
            return command_func(*args, **kwargs)

        signature = inspect.signature(command_func, eval_str=True)
        json_parameter = inspect.Parameter(
            "json_output",
            inspect.Parameter.KEYWORD_ONLY,
            default=False,
            annotation=Annotated[bool, typer.Option("--json", help="Shortcut for '--format json'.")],
        )
        wrapper.__signature__ = signature.replace(  # type: ignore[attr-defined]
            parameters=[*signature.parameters.values(), json_parameter]
        )
        return wrapper

    return decorator
