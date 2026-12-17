import json

import httpx
import pytest
import typer

from cli.commons.enums import OutputFormatFieldsEnum
from cli.commons.output import build_error
from cli.commons.output import requested_format


def _http_error(status_code: int, **response_kwargs) -> httpx.HTTPStatusError:
    request = httpx.Request("GET", "https://example.com", headers={"X-Auth-Token": "BBFF-secret"})
    response = httpx.Response(status_code, request=request, **response_kwargs)
    return httpx.HTTPStatusError("raw", request=request, response=response)


@pytest.mark.parametrize(
    ("exception", "expected"),
    [
        (
            _http_error(404, json={"code": 404001, "message": "Not found."}),
            {
                "type": "HTTPStatusError",
                "message": "Not found.",
                "hint": None,
                "status_code": 404,
                "details": {"code": 404001, "message": "Not found."},
            },
        ),
        (
            _http_error(400, json={"label": ["Already exists."]}),
            {
                "type": "HTTPStatusError",
                "message": '{"label": ["Already exists."]}',
                "hint": None,
                "status_code": 400,
                "details": {"label": ["Already exists."]},
            },
        ),
        (
            _http_error(502, html="<html>Bad gateway</html>"),
            {
                "type": "HTTPStatusError",
                "message": "HTTP 502 Bad Gateway",
                "hint": None,
                "status_code": 502,
                "details": None,
            },
        ),
        (
            httpx.ConnectError("Name or service not known"),
            {
                "type": "ConnectError",
                "message": "Name or service not known",
                "hint": "Check your network connection and the 'api_domain' of your profile.",
                "status_code": None,
                "details": None,
            },
        ),
        (
            typer.Abort(),
            {"type": "Abort", "message": "Aborted.", "hint": None, "status_code": None, "details": None},
        ),
    ],
)
def test_build_error(exception, expected):
    error = build_error(exception)
    assert error == expected
    assert "BBFF-secret" not in json.dumps(error)


@pytest.mark.parametrize(
    ("args", "env", "expected"),
    [
        ([], "", OutputFormatFieldsEnum.TABLE),
        ([], "machine", OutputFormatFieldsEnum.MACHINE),
        ([], "invalid", OutputFormatFieldsEnum.TABLE),
        (["devices", "list", "--json"], "machine", OutputFormatFieldsEnum.JSON),
        (["devices", "list", "--format", "json"], "", OutputFormatFieldsEnum.JSON),
        (["devices", "list", "--format=machine"], "", OutputFormatFieldsEnum.MACHINE),
        (["devices", "list", "--format"], "", OutputFormatFieldsEnum.TABLE),
        (["devices", "add", "--", "--json"], "", OutputFormatFieldsEnum.TABLE),
    ],
)
def test_requested_format(monkeypatch, args, env, expected):
    monkeypatch.setenv("UBIDOTS_OUTPUT_FORMAT", env)
    assert requested_format(args) == expected
