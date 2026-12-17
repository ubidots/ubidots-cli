import json

import httpx
import pytest
import respx
from typer.main import get_command
from typer.testing import CliRunner

from cli.config.models import ProfileConfigModel
from cli.main import app

API_DOMAIN = "https://example.com"
DEVICES_URL = f"{API_DOMAIN}/api/v2.0/devices/"
ROWS = [{"id": "1", "label": "a", "name": "Sensor A"}]
runner = CliRunner()


@pytest.fixture
def profile(monkeypatch):
    monkeypatch.delenv("UBIDOTS_OUTPUT_FORMAT", raising=False)
    config = ProfileConfigModel(api_domain=API_DOMAIN, access_token="BBFF-secret")
    monkeypatch.setattr("cli.devices.commands.get_configuration", lambda **_: config)
    return config


def _leaf_commands(command, path=()):
    subcommands = getattr(command, "commands", None)
    if subcommands is None:
        yield path, command
        return
    for name, subcommand in subcommands.items():
        yield from _leaf_commands(subcommand, (*path, name))


def test_json_shortcut_exists_wherever_format_does():
    options = {
        " ".join(path): {option for param in command.params for option in param.opts}
        for path, command in _leaf_commands(get_command(app))
    }
    assert {path for path, opts in options.items() if "--format" in opts} == {
        path for path, opts in options.items() if "--json" in opts
    }
    assert {path for path, opts in options.items() if "--format" not in opts} == {
        "login",
        "logout",
        "apps menu schema",
    }


@respx.mock
def test_default_output_is_a_table(profile):
    respx.get(url__startswith=DEVICES_URL).respond(json={"results": ROWS})
    result = runner.invoke(app, ["devices", "list"])
    assert result.exit_code == 0
    assert "Sensor A" in result.stdout
    assert "┃ label ┃" in result.stdout


@respx.mock
@pytest.mark.parametrize("flags", [["--json"], ["--format", "json"], ["--json", "--format", "json"]])
def test_json_output_is_only_the_data(profile, flags):
    respx.get(url__startswith=DEVICES_URL).respond(json={"results": ROWS})
    result = runner.invoke(app, ["devices", "list", *flags])
    assert (result.exit_code, json.loads(result.stdout), result.stderr) == (0, ROWS, "")


@respx.mock
def test_profile_format_is_kept(profile):
    profile.output_format = "machine"
    respx.get(url__startswith=DEVICES_URL).respond(json={"results": ROWS})
    result = runner.invoke(app, ["devices", "list"])
    assert json.loads(result.stdout)["data"] == ROWS


@respx.mock
def test_http_error_in_json_goes_to_stderr(profile):
    body = {"code": 404001, "message": "Not found."}
    respx.get(url__startswith=DEVICES_URL).respond(404, json=body)
    result = runner.invoke(app, ["devices", "get", "--label", "nope", "--json"])
    assert (result.exit_code, result.stdout, json.loads(result.stderr)) == (
        1,
        "",
        {
            "error": {
                "type": "HTTPStatusError",
                "message": "Not found.",
                "hint": None,
                "status_code": 404,
                "details": body,
            }
        },
    )


@respx.mock
def test_network_error_never_shows_a_traceback(profile):
    respx.get(url__startswith=DEVICES_URL).mock(side_effect=httpx.ConnectError("No route to host"))
    text = runner.invoke(app, ["devices", "list"])
    structured = runner.invoke(app, ["devices", "list", "--json"])
    assert (text.exit_code, text.stdout) == (1, "")
    assert "> [ERROR]: No route to host" in text.stderr
    assert (structured.exit_code, structured.stdout) == (1, "")
    assert json.loads(structured.stderr)["error"]["type"] == "ConnectError"


def test_usage_error_in_json():
    result = runner.invoke(app, ["devices", "list", "--json", "--nope"])
    error = json.loads(result.stderr)["error"]
    assert (result.exit_code, result.stdout) == (2, "")
    assert error == {
        "type": "NoSuchOption",
        "message": error["message"],
        "hint": "Run 'ubidots devices list --help' for usage.",
        "status_code": None,
        "details": None,
    }
    assert "--nope" in error["message"]


def test_usage_error_in_machine_keeps_the_envelope_on_stdout():
    result = runner.invoke(app, ["devices", "nope", "--format", "machine"])
    envelope = json.loads(result.stdout)
    assert (result.exit_code, result.stderr) == (2, "")
    assert (envelope["status"], envelope["command"], envelope["meta"]["exit_code"]) == ("error", "devices", 2)


def test_json_conflicts_with_another_format(profile):
    result = runner.invoke(app, ["devices", "list", "--json", "--format", "machine"])
    assert result.exit_code == 2
    assert json.loads(result.stderr)["error"]["message"] == (
        "Invalid value: Use either '--json' or '--format', not both."
    )


def test_missing_profile_in_json(monkeypatch, tmp_path):
    monkeypatch.setattr("cli.config.helpers.settings.CONFIG.PROFILES_PATH", tmp_path)
    result = runner.invoke(app, ["devices", "list", "--profile", "ghost", "--json"])
    assert (result.exit_code, result.stdout) == (1, "")
    assert json.loads(result.stderr)["error"]["type"] == "FileNotFoundError"


def test_help_exits_successfully_with_json():
    result = runner.invoke(app, ["devices", "list", "--json", "--help"])
    assert result.exit_code == 0
    assert "--format" in result.stdout
