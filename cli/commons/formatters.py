import json
from abc import ABC
from abc import abstractmethod
from typing import Any
from typing import NoReturn

import typer

from cli.commons.enums import OutputFormatFieldsEnum
from cli.commons.output import build_envelope
from cli.commons.output import exit_with_error
from cli.commons.output import format_from_env
from cli.commons.output import update_session
from cli.commons.styles import print_colored_table
from cli.commons.utils import exit_with_success_message
from cli.config.models import ProfileConfigModel

NO_RESULTS_MESSAGE = "No results found."


class OutputFormatter(ABC):
    structured: bool = True

    def __init__(self, command: str) -> None:
        self.command = command

    @abstractmethod
    def emit_results(self, results: list[dict] | dict, **table_kwargs: Any) -> None: ...

    @abstractmethod
    def emit_success(self, message: str, data: dict | None = None) -> NoReturn: ...

    @abstractmethod
    def emit_error(
        self, exception: Exception, message: str = "", hint: str | None = None, exit_code: int = 1
    ) -> NoReturn: ...


class MachineOutputFormatter(OutputFormatter):
    def emit_results(self, results: list[dict] | dict, **table_kwargs: Any) -> None:
        typer.echo(json.dumps(build_envelope(command=self.command, data=results)))

    def emit_success(self, message: str, data: dict | None = None) -> NoReturn:
        self.emit_results({"message": message, **(data or {})})
        raise typer.Exit(0)

    def emit_error(
        self, exception: Exception, message: str = "", hint: str | None = None, exit_code: int = 1
    ) -> NoReturn:
        exit_with_error(
            exception=exception,
            message=message,
            hint=hint,
            exit_code=exit_code,
            format=OutputFormatFieldsEnum.MACHINE,
            command=self.command,
        )


class HumanOutputFormatter(OutputFormatter):
    def __init__(self, command: str, raw_json: bool = False) -> None:
        super().__init__(command)
        self.raw_json = raw_json
        self.structured = raw_json

    def emit_results(self, results: list[dict] | dict, **table_kwargs: Any) -> None:
        if self.raw_json:
            typer.echo(json.dumps(results))
            return
        if not results:
            typer.echo(NO_RESULTS_MESSAGE, err=True)
            return
        print_colored_table(results=[results] if isinstance(results, dict) else results, **table_kwargs)

    def emit_success(self, message: str, data: dict | None = None) -> NoReturn:
        if self.raw_json:
            self.emit_results({"message": message, **(data or {})})
            raise typer.Exit(0)
        exit_with_success_message(message)

    def emit_error(
        self, exception: Exception, message: str = "", hint: str | None = None, exit_code: int = 1
    ) -> NoReturn:
        exit_with_error(
            exception=exception,
            message=message,
            hint=hint,
            exit_code=exit_code,
            format=OutputFormatFieldsEnum.JSON if self.raw_json else OutputFormatFieldsEnum.TABLE,
            command=self.command,
        )


def resolve_formatter(
    flag: OutputFormatFieldsEnum | None,
    active_config: ProfileConfigModel | None,
    command: str,
) -> OutputFormatter:
    profile_format = active_config.output_format if active_config is not None else None
    effective = flag or format_from_env() or profile_format or OutputFormatFieldsEnum.get_default_format()
    update_session(format=effective, command=command)
    if effective == OutputFormatFieldsEnum.MACHINE:
        return MachineOutputFormatter(command=command)
    return HumanOutputFormatter(command=command, raw_json=effective == OutputFormatFieldsEnum.JSON)
