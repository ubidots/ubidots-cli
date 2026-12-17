from unittest import TestCase
from unittest.mock import ANY
from unittest.mock import MagicMock
from unittest.mock import patch

from typer.testing import CliRunner

from cli.organizations.commands import app as organizations_app

runner = CliRunner()


@patch("cli.organizations.commands.get_configuration", return_value=MagicMock())
@patch("cli.organizations.handlers.list_organizations")
class TestListCommand(TestCase):
    def test_list_with_defaults(self, mock_list, _):
        result = runner.invoke(organizations_app, ["list"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_list.assert_called_once_with(
            active_config=ANY,
            fields="id,name,label,createdAt",
            page_size=None,
            page=None,
            formatter=ANY,
        )

    def test_list_with_format_json(self, mock_list, _):
        result = runner.invoke(organizations_app, ["list", "--format", "json"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_list.assert_called_once()

    def test_list_with_pagination(self, mock_list, _):
        result = runner.invoke(organizations_app, ["list", "--page", "2", "--page-size", "5"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_list.assert_called_once_with(
            active_config=ANY,
            fields=ANY,
            page_size=5,
            page=2,
            formatter=ANY,
        )

    def test_list_with_invalid_page_size_string(self, mock_list, _):
        result = runner.invoke(organizations_app, ["list", "--page-size", "abc"])
        self.assertNotEqual(result.exit_code, 0)
        mock_list.assert_not_called()

    def test_list_with_custom_fields(self, mock_list, _):
        result = runner.invoke(organizations_app, ["list", "--fields", "id,name"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_list.assert_called_once_with(
            active_config=ANY,
            fields="id,name",
            page_size=None,
            page=None,
            formatter=ANY,
        )


@patch("cli.organizations.commands.get_configuration", return_value=MagicMock())
@patch("cli.organizations.handlers.get_organization")
class TestGetCommand(TestCase):
    def test_get_by_id(self, mock_get, _):
        result = runner.invoke(organizations_app, ["get", "--id", "org123"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_get.assert_called_once_with(
            org_id="org123",
            active_config=ANY,
            formatter=ANY,
        )

    def test_get_by_label(self, mock_get, _):
        result = runner.invoke(organizations_app, ["get", "--label", "acme"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_get.assert_called_once_with(
            org_id="~acme",
            active_config=ANY,
            formatter=ANY,
        )

    def test_get_both_id_and_label_is_error(self, mock_get, _):
        result = runner.invoke(organizations_app, ["get", "--id", "org123", "--label", "acme"])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("mutually exclusive", result.output)
        mock_get.assert_not_called()

    def test_get_no_flags_is_error(self, mock_get, _):
        result = runner.invoke(organizations_app, ["get"])
        self.assertEqual(result.exit_code, 1)
        mock_get.assert_not_called()


@patch("cli.organizations.commands.get_configuration", return_value=MagicMock())
@patch("cli.organizations.handlers.create_organization")
class TestCreateCommand(TestCase):
    def test_create_with_name(self, mock_create, _):
        result = runner.invoke(organizations_app, ["create", "--name", "Acme"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_create.assert_called_once_with(
            name="Acme",
            active_config=ANY,
            formatter=ANY,
        )

    def test_create_without_name_is_error(self, mock_create, _):
        result = runner.invoke(organizations_app, ["create"])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("--name is required", result.output)
        mock_create.assert_not_called()


@patch("cli.organizations.commands.get_configuration", return_value=MagicMock())
@patch("cli.organizations.handlers.update_organization")
class TestUpdateCommand(TestCase):
    def test_update_with_name(self, mock_update, _):
        result = runner.invoke(organizations_app, ["update", "--id", "org123", "--name", "New Name"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_update.assert_called_once_with(
            org_id="org123",
            name="New Name",
            label=None,
            description=None,
            is_active=None,
            app_key=None,
            properties=None,
            active_config=ANY,
            formatter=ANY,
        )

    def test_update_with_label(self, mock_update, _):
        result = runner.invoke(organizations_app, ["update", "--id", "org123", "--label", "new-label"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_update.assert_called_once_with(
            org_id="org123",
            name=None,
            label="new-label",
            description=None,
            is_active=None,
            app_key=None,
            properties=None,
            active_config=ANY,
            formatter=ANY,
        )

    def test_update_with_description(self, mock_update, _):
        result = runner.invoke(organizations_app, ["update", "--id", "org123", "--description", "A description"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_update.assert_called_once_with(
            org_id="org123",
            name=None,
            label=None,
            description="A description",
            is_active=None,
            app_key=None,
            properties=None,
            active_config=ANY,
            formatter=ANY,
        )

    def test_update_with_is_active(self, mock_update, _):
        result = runner.invoke(organizations_app, ["update", "--id", "org123", "--is-active"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_update.assert_called_once_with(
            org_id="org123",
            name=None,
            label=None,
            description=None,
            is_active=True,
            app_key=None,
            properties=None,
            active_config=ANY,
            formatter=ANY,
        )

    def test_update_with_no_is_active(self, mock_update, _):
        result = runner.invoke(organizations_app, ["update", "--id", "org123", "--no-is-active"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_update.assert_called_once_with(
            org_id="org123",
            name=None,
            label=None,
            description=None,
            is_active=False,
            app_key=None,
            properties=None,
            active_config=ANY,
            formatter=ANY,
        )

    def test_update_with_app_key(self, mock_update, _):
        result = runner.invoke(organizations_app, ["update", "--id", "org123", "--app-key", "my-app"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_update.assert_called_once_with(
            org_id="org123",
            name=None,
            label=None,
            description=None,
            is_active=None,
            app_key="my-app",
            properties=None,
            active_config=ANY,
            formatter=ANY,
        )

    def test_update_with_properties(self, mock_update, _):
        result = runner.invoke(organizations_app, ["update", "--id", "org123", "--properties", '{"key": "value"}'])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_update.assert_called_once_with(
            org_id="org123",
            name=None,
            label=None,
            description=None,
            is_active=None,
            app_key=None,
            properties={"key": "value"},
            active_config=ANY,
            formatter=ANY,
        )

    def test_update_with_invalid_properties_json_is_error(self, mock_update, _):
        result = runner.invoke(organizations_app, ["update", "--id", "org123", "--properties", "not-json"])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("valid JSON object", result.output)
        mock_update.assert_not_called()

    def test_update_with_properties_non_object_is_error(self, mock_update, _):
        result = runner.invoke(organizations_app, ["update", "--id", "org123", "--properties", '"string"'])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("valid JSON object", result.output)
        mock_update.assert_not_called()

    def test_update_without_fields_is_error(self, mock_update, _):
        result = runner.invoke(organizations_app, ["update", "--id", "org123"])
        self.assertEqual(result.exit_code, 1)
        self.assertIn("at least one field to update must be provided", result.output)
        mock_update.assert_not_called()


@patch("cli.organizations.commands.get_configuration", return_value=MagicMock())
@patch("cli.organizations.handlers.delete_organization")
class TestDeleteCommand(TestCase):
    def test_delete_with_yes_flag(self, mock_delete, _):
        result = runner.invoke(organizations_app, ["delete", "--id", "org123", "--yes"])
        self.assertEqual(result.exit_code, 0, result.output)
        mock_delete.assert_called_once_with(
            org_id="org123",
            active_config=ANY,
            formatter=ANY,
        )

    def test_delete_interactive_confirm_yes(self, mock_delete, _):
        with patch("cli.organizations.commands.sys") as mock_sys:
            mock_sys.stdin.isatty.return_value = True
            result = runner.invoke(organizations_app, ["delete", "--id", "org123"], input="y\n")
        self.assertEqual(result.exit_code, 0, result.output)
        mock_delete.assert_called_once()

    def test_delete_interactive_confirm_no(self, mock_delete, _):
        with patch("cli.organizations.commands.sys") as mock_sys:
            mock_sys.stdin.isatty.return_value = True
            result = runner.invoke(organizations_app, ["delete", "--id", "org123"], input="n\n")
        self.assertEqual(result.exit_code, 0)
        mock_delete.assert_not_called()

    def test_delete_non_interactive_without_yes_is_error(self, mock_delete, _):
        # CliRunner stdin.isatty() is always False -- command should exit 1
        result = runner.invoke(organizations_app, ["delete", "--id", "org123"])
        self.assertEqual(result.exit_code, 1)
        mock_delete.assert_not_called()
