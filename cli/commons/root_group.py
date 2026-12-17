import sys
from collections.abc import Sequence
from typing import Any
from typing import NoReturn

import httpx
import typer
from typer.core import TyperGroup

from cli.commons.enums import OutputFormatFieldsEnum
from cli.commons.output import OutputSession
from cli.commons.output import exit_with_error
from cli.commons.output import output_session
from cli.commons.output import requested_format


def _exit_with_unhandled_error(error: Exception, session: OutputSession) -> NoReturn:
    if isinstance(error, typer.Exit):
        raise error
    if isinstance(error, typer.TyperException):
        target = f"ubidots {session.command}".strip()
        exit_with_error(error, hint=f"Run '{target} --help' for usage.", exit_code=error.exit_code)
    if isinstance(error, httpx.HTTPError) or session.format != OutputFormatFieldsEnum.TABLE:
        exit_with_error(error)
    raise error


class RootGroup(TyperGroup):
    def _command_path(self, args: Sequence[str]) -> str:
        path: list[str] = []
        command: Any = self
        for arg in args:
            command = getattr(command, "commands", {}).get(arg)
            if command is None:
                break
            path.append(arg)
        return " ".join(path)

    def _run(self, standalone_mode: bool, session: OutputSession, options: dict[str, Any]) -> Any:
        try:
            return super().main(standalone_mode=standalone_mode, **options)
        except Exception as error:
            _exit_with_unhandled_error(error, session)

    def main(
        self,
        args: Sequence[str] | None = None,
        prog_name: str | None = None,
        complete_var: str | None = None,
        standalone_mode: bool = True,
        windows_expand_args: bool = True,
        **extra: Any,
    ) -> Any:
        options = {
            "args": args,
            "prog_name": prog_name,
            "complete_var": complete_var,
            "windows_expand_args": windows_expand_args,
            **extra,
        }
        if not standalone_mode:
            return super().main(standalone_mode=False, **options)

        given_args = list(sys.argv[1:] if args is None else args)
        with output_session(format=requested_format(given_args), command=self._command_path(given_args)) as session:
            renders_text = session.format == OutputFormatFieldsEnum.TABLE
            try:
                result = self._run(standalone_mode=renders_text, session=session, options=options)
            except typer.Exit as exit_signal:
                result = exit_signal.exit_code
        sys.exit(result if isinstance(result, int) else 0)
