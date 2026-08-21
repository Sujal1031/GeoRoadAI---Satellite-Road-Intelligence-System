"""
Unit and Integration Test Suite for Python Modular Email Service.
Run with:
    python -m unittest discover
or:
    python test_email_service.py
"""

import unittest
from email_service import (
    AppConfig,
    Attachment,
    EmailAddress,
    EmailMessage,
    EmailProviderError,
    EmailService,
    EmailTemplateConfig,
    MockEmailProvider,
    TemplateEngine,
    TerminalLogger,
    calculate_backoff,
    is_transient_error,
    with_retry,
)


class TestEmailValidator(unittest.TestCase):
    def setUp(self):
        self.mock_provider = MockEmailProvider()
        self.config = AppConfig(email_provider="mock", max_retries=1)
        self.service = EmailService(
            provider=self.mock_provider,
            logger=TerminalLogger(level="NONE"),
            config=self.config,
        )

    def test_valid_email_send(self):
        msg = EmailMessage(
            to="recipient@example.com",
            subject="Test Subject",
            text="Hello world plain text",
        )
        result = self.service.send(msg)
        self.assertTrue(result.success)
        self.assertEqual(len(self.mock_provider.sent_messages), 1)

        sent = self.mock_provider.sent_messages[0]
        self.assertEqual(sent.to[0].email, "recipient@example.com")
        self.assertEqual(sent.subject, "Test Subject")
        self.assertEqual(sent.text, "Hello world plain text")

    def test_invalid_email_syntax_fails(self):
        msg = EmailMessage(
            to="not-an-email-address",
            subject="Invalid Test",
            text="Body",
        )
        with self.assertRaises(ValueError):
            self.service.send(msg)

    def test_empty_subject_fails(self):
        msg = EmailMessage(
            to="valid@example.com",
            subject="   ",
            text="Body",
        )
        with self.assertRaises(ValueError):
            self.service.send(msg)

    def test_empty_body_and_template_fails(self):
        msg = EmailMessage(
            to="valid@example.com",
            subject="No Content",
        )
        with self.assertRaises(ValueError):
            self.service.send(msg)

    def test_cc_and_bcc_parsing(self):
        msg = EmailMessage(
            to="main@example.com",
            cc=["cc1@example.com", EmailAddress(name="Manager", email="manager@example.com")],
            bcc="audit@example.com",
            subject="Reporting",
            text="Report data",
        )
        self.service.send(msg)
        sent = self.mock_provider.sent_messages[0]
        self.assertEqual(len(sent.cc), 2)
        self.assertEqual(sent.cc[1].name, "Manager")
        self.assertEqual(len(sent.bcc), 1)


class TestTemplateEngine(unittest.TestCase):
    def setUp(self):
        self.engine = TemplateEngine()

    def test_variable_interpolation_and_html_escaping(self):
        template = "<p>Hello {{name}} & welcome to {{app}}!</p>"
        res = self.engine.render_string(template, {"name": "Bob <Smith> & Co", "app": "Service"})
        self.assertEqual(res, "<p>Hello Bob &lt;Smith&gt; &amp; Co & welcome to Service!</p>")

    def test_raw_html_interpolation(self):
        template = "<div>{{{rawHtml}}}</div>"
        res = self.engine.render_string(template, {"rawHtml": "<b>Bold text</b>"})
        self.assertEqual(res, "<div><b>Bold text</b></div>")

    def test_nested_properties(self):
        template = "User: {{user.profile.title}}"
        res = self.engine.render_string(template, {"user": {"profile": {"title": "Engineer"}}})
        self.assertEqual(res, "User: Engineer")

    def test_if_and_unless_conditionals(self):
        template = "{{#if isVip}}👑 VIP{{/if}}{{#unless isVip}}Regular{{/unless}}"
        res_vip = self.engine.render_string(template, {"isVip": True})
        self.assertEqual(res_vip, "👑 VIP")
        res_reg = self.engine.render_string(template, {"isVip": False})
        self.assertEqual(res_reg, "Regular")

    def test_each_loop_with_objects(self):
        template = "<ul>{{#each items}}<li>{{@index}}: {{name}} (${{price}})</li>{{/each}}</ul>"
        data = {"items": [{"name": "Item A", "price": 10}, {"name": "Item B", "price": 25}]}
        res = self.engine.render_string(template, data)
        self.assertEqual(res, "<ul><li>0: Item A ($10)</li><li>1: Item B ($25)</li></ul>")

    def test_each_loop_with_primitives(self):
        template = "Tags: {{#each tags}}#{{this}} {{/each}}"
        res = self.engine.render_string(template, {"tags": ["python", "email", "cli"]})
        self.assertEqual(res, "Tags: #python #email #cli ")


class TestRetryAndResilience(unittest.TestCase):
    def test_backoff_within_bounds(self):
        delay = calculate_backoff(attempt=2, base_delay_ms=100, max_delay_ms=1000)
        # 100 * 2^2 = 400ms = 0.4s max
        self.assertGreaterEqual(delay, 0.0)
        self.assertLessEqual(delay, 0.4)

    def test_transient_error_detection(self):
        transient_err = EmailProviderError("503 Service Unavailable", is_transient=True)
        perm_err = EmailProviderError("401 Unauthorized", is_transient=False)
        self.assertTrue(is_transient_error(transient_err))
        self.assertFalse(is_transient_error(perm_err))

    def test_retry_recovery_on_mock_failures(self):
        mock_provider = MockEmailProvider()
        mock_provider.simulate_failures(count=2)  # Fails twice, 3rd attempt succeeds

        config = AppConfig(
            email_provider="mock",
            max_retries=3,
            retry_base_delay_ms=10,
            retry_max_delay_ms=50,
        )
        service = EmailService(
            provider=mock_provider,
            logger=TerminalLogger(level="NONE"),
            config=config,
        )

        msg = EmailMessage(to="recovery@example.com", subject="Recovery Test", text="Should succeed")
        result = service.send(msg)
        self.assertTrue(result.success)
        self.assertEqual(len(mock_provider.sent_messages), 1)

    def test_abort_on_non_transient_error(self):
        mock_provider = MockEmailProvider()
        perm_err = EmailProviderError("Invalid recipient domain", is_transient=False)
        mock_provider.simulate_failures(count=1, error=perm_err)

        service = EmailService(
            provider=mock_provider,
            logger=TerminalLogger(level="NONE"),
            config=AppConfig(email_provider="mock", max_retries=3, retry_base_delay_ms=5),
        )

        with self.assertRaises(EmailProviderError):
            service.send(EmailMessage(to="target@example.com", subject="Test", text="Hi"))


class TestAttachments(unittest.TestCase):
    def test_attachment_handling(self):
        mock_provider = MockEmailProvider()
        service = EmailService(
            provider=mock_provider,
            logger=TerminalLogger(level="NONE"),
            config=AppConfig(email_provider="mock"),
        )

        sample_bytes = b"Hello from memory buffer"
        msg = EmailMessage(
            to="files@example.com",
            subject="Invoice File",
            text="Please find document attached.",
            attachments=[
                Attachment(filename="sample.txt", content=sample_bytes, content_type="text/plain"),
            ],
        )

        service.send(msg)
        sent = mock_provider.sent_messages[0]
        self.assertEqual(len(sent.attachments), 1)
        self.assertEqual(sent.attachments[0].filename, "sample.txt")
        self.assertEqual(sent.attachments[0].content, sample_bytes)


if __name__ == "__main__":
    unittest.main()
