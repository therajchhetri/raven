from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from raven.scheduler.daily import sync_invalid_tokens

SERVER_URL = "https://push.example.com"


class TestSyncInvalidTokens(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.addCleanup(frappe.db.rollback)
		self.make_api_call = self.enterContext(
			patch("raven.utils.make_api_call", return_value={"message": {"invalid_tokens": []}})
		)
		self.log_error = self.enterContext(patch("frappe.log_error"))

	def set_push_settings(self, service: str, server_url: str | None = None):
		settings = frappe.get_single("Raven Settings")
		settings.push_notification_service = service
		settings.push_notification_server_url = server_url
		settings.push_notification_api_key = "key" if server_url else None
		settings.push_notification_api_secret = "secret" if server_url else None
		settings.flags.ignore_validate = True
		settings.save()

	def test_does_nothing_when_push_is_not_set_up(self):
		self.set_push_settings("Raven")
		sync_invalid_tokens()
		self.make_api_call.assert_not_called()
		self.log_error.assert_not_called()

	def test_does_nothing_when_push_uses_frappe_cloud(self):
		self.set_push_settings("Frappe Cloud", SERVER_URL)
		sync_invalid_tokens()
		self.make_api_call.assert_not_called()
		self.log_error.assert_not_called()

	def test_asks_the_push_server_when_push_is_set_up(self):
		self.set_push_settings("Raven", SERVER_URL)
		sync_invalid_tokens()
		self.make_api_call.assert_called_once()
		self.assertTrue(self.make_api_call.call_args.kwargs["url"].startswith(SERVER_URL))
		self.log_error.assert_not_called()
