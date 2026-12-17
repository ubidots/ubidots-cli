import json
from datetime import datetime
from unittest.mock import MagicMock
from unittest.mock import patch

import pytest
import typer

from cli.commons.enums import OutputFormatFieldsEnum
from cli.commons.formatters import HumanOutputFormatter
from cli.commons.formatters import MachineOutputFormatter
from cli.commons.formatters import resolve_formatter


def test_machine_emit_results_list(capsys):
    fmt = MachineOutputFormatter(command="devices list")
    fmt.emit_results([{"id": "abc", "label": "dev"}])
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "success"
    assert out["command"] == "devices list"
    assert out["data"] == [{"id": "abc", "label": "dev"}]
    assert out["error"] is None
    assert out["meta"]["exit_code"] == 0
    assert "timestamp" in out["meta"]


def test_machine_emit_results_timestamp_is_iso8601(capsys):
    fmt = MachineOutputFormatter(command="test")
    fmt.emit_results([])
    out = json.loads(capsys.readouterr().out)
    datetime.strptime(out["meta"]["timestamp"], "%Y-%m-%dT%H:%M:%SZ")


def test_machine_emit_results_dict(capsys):
    fmt = MachineOutputFormatter(command="devices get")
    fmt.emit_results({"id": "abc", "label": "dev"})
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "success"
    assert out["data"] == {"id": "abc", "label": "dev"}


def test_machine_emit_success_message_only(capsys):
    fmt = MachineOutputFormatter(command="devices delete")
    with pytest.raises(typer.Exit) as exc_info:
        fmt.emit_success("Device removed successfully.")
    assert exc_info.value.exit_code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "success"
    assert out["data"] == {"message": "Device removed successfully."}
    assert out["error"] is None


def test_machine_emit_success_with_data(capsys):
    fmt = MachineOutputFormatter(command="functions dev start")
    with pytest.raises(typer.Exit):
        fmt.emit_success("Started.", data={"label": "my_fn", "url": "http://localhost:5678"})
    out = json.loads(capsys.readouterr().out)
    assert out["data"]["label"] == "my_fn"
    assert out["data"]["url"] == "http://localhost:5678"
    assert out["data"]["message"] == "Started."


def test_machine_emit_error(capsys):
    fmt = MachineOutputFormatter(command="devices get")
    with pytest.raises(typer.Exit) as exc_info:
        fmt.emit_error(ValueError("Not found"), message="Device not found.", hint="Check the label.", exit_code=4)
    captured = capsys.readouterr()
    envelope = json.loads(captured.out)
    assert exc_info.value.exit_code == 4
    assert captured.err == ""
    assert envelope == {
        "status": "error",
        "command": "devices get",
        "data": None,
        "error": {
            "type": "ValueError",
            "message": "Device not found.",
            "hint": "Check the label.",
            "status_code": None,
            "details": None,
        },
        "meta": {"exit_code": 4, "timestamp": envelope["meta"]["timestamp"]},
    }


def test_human_emit_results_table():
    fmt = HumanOutputFormatter(command="devices list", raw_json=False)
    with patch("cli.commons.formatters.print_colored_table") as mock_table:
        fmt.emit_results([{"id": "abc"}])
        mock_table.assert_called_once_with(results=[{"id": "abc"}])


def test_human_emit_results_dict_wrapped_in_list():
    fmt = HumanOutputFormatter(command="devices get", raw_json=False)
    with patch("cli.commons.formatters.print_colored_table") as mock_table:
        fmt.emit_results({"id": "abc"})
        mock_table.assert_called_once_with(results=[{"id": "abc"}])


def test_human_emit_results_forwards_table_kwargs():
    fmt = HumanOutputFormatter(command="devices list", raw_json=False)
    with patch("cli.commons.formatters.print_colored_table") as mock_table:
        fmt.emit_results([{"id": "abc"}], column_order=["id"])
        mock_table.assert_called_once_with(results=[{"id": "abc"}], column_order=["id"])


def test_human_emit_results_raw_json(capsys):
    fmt = HumanOutputFormatter(command="devices list", raw_json=True)
    fmt.emit_results([{"id": "abc"}])
    out = capsys.readouterr().out.strip()
    assert json.loads(out) == [{"id": "abc"}]


def test_human_emit_results_empty_table_warns_on_stderr(capsys):
    HumanOutputFormatter(command="devices list").emit_results([])
    assert capsys.readouterr() == ("", "No results found.\n")


def test_human_emit_results_empty_raw_json_is_an_empty_list(capsys):
    HumanOutputFormatter(command="devices list", raw_json=True).emit_results([])
    assert capsys.readouterr() == ("[]\n", "")


def test_human_emit_success(capsys):
    with pytest.raises(typer.Exit) as exc_info:
        HumanOutputFormatter(command="devices delete").emit_success("Done.", data={"id": "abc"})
    assert exc_info.value.exit_code == 0
    assert capsys.readouterr() == ("\n> [DONE]: Done.\n\n", "")


def test_human_emit_success_raw_json(capsys):
    with pytest.raises(typer.Exit) as exc_info:
        HumanOutputFormatter(command="devices delete", raw_json=True).emit_success("Done.", data={"id": "abc"})
    captured = capsys.readouterr()
    assert exc_info.value.exit_code == 0
    assert json.loads(captured.out) == {"message": "Done.", "id": "abc"}
    assert captured.err == ""


def test_human_emit_error(capsys):
    with pytest.raises(typer.Exit) as exc_info:
        HumanOutputFormatter(command="devices get").emit_error(RuntimeError("boom"), hint="Try again.")
    assert exc_info.value.exit_code == 1
    assert capsys.readouterr() == ("", "\n> [ERROR]: boom\n\n[HINT]: Try again.\n\n")


def test_human_emit_error_raw_json(capsys):
    with pytest.raises(typer.Exit) as exc_info:
        HumanOutputFormatter(command="devices get", raw_json=True).emit_error(RuntimeError("boom"))
    captured = capsys.readouterr()
    assert exc_info.value.exit_code == 1
    assert captured.out == ""
    assert json.loads(captured.err) == {
        "error": {"type": "RuntimeError", "message": "boom", "hint": None, "status_code": None, "details": None}
    }


def test_resolve_formatter_flag_takes_priority(monkeypatch):
    monkeypatch.setenv("UBIDOTS_OUTPUT_FORMAT", "table")
    mock_config = MagicMock()
    mock_config.output_format = OutputFormatFieldsEnum.TABLE
    result = resolve_formatter(
        flag=OutputFormatFieldsEnum.MACHINE,
        active_config=mock_config,
        command="devices list",
    )
    assert isinstance(result, MachineOutputFormatter)


def test_resolve_formatter_env_var_beats_profile(monkeypatch):
    monkeypatch.setenv("UBIDOTS_OUTPUT_FORMAT", "machine")
    mock_config = MagicMock()
    mock_config.output_format = OutputFormatFieldsEnum.TABLE
    result = resolve_formatter(flag=None, active_config=mock_config, command="devices list")
    assert isinstance(result, MachineOutputFormatter)


def test_resolve_formatter_profile_used_when_no_flag_no_env(monkeypatch):
    monkeypatch.delenv("UBIDOTS_OUTPUT_FORMAT", raising=False)
    mock_config = MagicMock()
    mock_config.output_format = OutputFormatFieldsEnum.TABLE
    result = resolve_formatter(flag=None, active_config=mock_config, command="devices list")
    assert isinstance(result, HumanOutputFormatter)
    assert result.raw_json is False


def test_resolve_formatter_json_flag_gives_human_raw(monkeypatch):
    monkeypatch.delenv("UBIDOTS_OUTPUT_FORMAT", raising=False)
    mock_config = MagicMock()
    mock_config.output_format = OutputFormatFieldsEnum.TABLE
    result = resolve_formatter(flag=OutputFormatFieldsEnum.JSON, active_config=mock_config, command="x")
    assert isinstance(result, HumanOutputFormatter)
    assert result.raw_json is True


def test_resolve_formatter_none_active_config_falls_to_default(monkeypatch):
    monkeypatch.delenv("UBIDOTS_OUTPUT_FORMAT", raising=False)
    result = resolve_formatter(flag=None, active_config=None, command="config")
    assert isinstance(result, HumanOutputFormatter)
    assert result.raw_json is False


def test_resolve_formatter_invalid_env_var_falls_to_profile(monkeypatch):
    monkeypatch.setenv("UBIDOTS_OUTPUT_FORMAT", "invalid_value")
    mock_config = MagicMock()
    mock_config.output_format = OutputFormatFieldsEnum.TABLE
    result = resolve_formatter(flag=None, active_config=mock_config, command="x")
    assert isinstance(result, HumanOutputFormatter)
    assert result.raw_json is False
