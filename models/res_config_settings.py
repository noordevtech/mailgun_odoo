# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging
import smtplib
import ssl

_logger = logging.getLogger(__name__)

MAILGUN_SMTP_HOST = 'smtp.mailgun.org'
MAILGUN_SMTP_PORT = 587
MAILGUN_PARAM_API_KEY = 'mailgun.api_key'
MAILGUN_PARAM_DOMAIN = 'mailgun.domain'
MAILGUN_PARAM_SIGNING_KEY = 'mailgun.webhook_signing_key'
MAILGUN_PARAM_SMTP_USER = 'mailgun.smtp_username'
MAILGUN_PARAM_SMTP_PASS = 'mailgun.smtp_password'


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # ── Mailgun fields ───────────────────────────────────────────────────────

    mailgun_api_key = fields.Char(
        string='API Key',
        config_parameter=MAILGUN_PARAM_API_KEY,
        help='Your Mailgun private API key (starts with key-...).',
    )
    mailgun_domain = fields.Char(
        string='Sending Domain',
        config_parameter=MAILGUN_PARAM_DOMAIN,
        help='Your Mailgun sending domain, e.g. mg.yourdomain.com.',
    )
    mailgun_webhook_signing_key = fields.Char(
        string='Webhook Signing Key',
        config_parameter=MAILGUN_PARAM_SIGNING_KEY,
        help='Found in Mailgun Dashboard → Webhooks → HTTP webhook signing key.',
    )
    mailgun_smtp_username = fields.Char(
        string='SMTP Username',
        config_parameter=MAILGUN_PARAM_SMTP_USER,
        help='Mailgun SMTP username (usually postmaster@<your-domain>).',
    )
    mailgun_smtp_password = fields.Char(
        string='SMTP Password',
        config_parameter=MAILGUN_PARAM_SMTP_PASS,
        help='Mailgun SMTP password (from Mailgun domain settings).',
    )

    # ── Lifecycle ────────────────────────────────────────────────────────────

    def set_values(self):
        super().set_values()
        self._update_mailgun_mail_server()

    def _update_mailgun_mail_server(self):
        """Sync the Mailgun ir.mail_server record with current settings."""
        IrMailServer = self.env['ir.mail_server']
        server = IrMailServer.search([('name', '=', 'Mailgun SMTP')], limit=1)

        smtp_user = self.mailgun_smtp_username or ''
        smtp_pass = self.mailgun_smtp_password or ''

        vals = {
            'smtp_host': MAILGUN_SMTP_HOST,
            'smtp_port': MAILGUN_SMTP_PORT,
            'smtp_encryption': 'starttls',
            'smtp_user': smtp_user,
            'smtp_pass': smtp_pass,
        }

        if server:
            server.write(vals)
        else:
            vals['name'] = 'Mailgun SMTP'
            IrMailServer.create(vals)

    # ── Actions ──────────────────────────────────────────────────────────────

    def action_test_mailgun_connection(self):
        """Test SMTP connection to Mailgun using the stored credentials."""
        smtp_user = self.env['ir.config_parameter'].sudo().get_param(MAILGUN_PARAM_SMTP_USER)
        smtp_pass = self.env['ir.config_parameter'].sudo().get_param(MAILGUN_PARAM_SMTP_PASS)

        if not smtp_user or not smtp_pass:
            raise UserError(_(
                'Please save your Mailgun SMTP Username and Password first.'
            ))

        try:
            context = ssl.create_default_context()
            with smtplib.SMTP(MAILGUN_SMTP_HOST, MAILGUN_SMTP_PORT, timeout=10) as server:
                server.ehlo()
                server.starttls(context=context)
                server.login(smtp_user, smtp_pass)
        except smtplib.SMTPAuthenticationError:
            raise UserError(_(
                'Authentication failed. Please check your Mailgun SMTP username and password.'
            ))
        except Exception as e:
            raise UserError(_('Connection to Mailgun SMTP failed: %s', str(e)))

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Mailgun Connection Successful'),
                'message': _('Successfully connected to smtp.mailgun.org.'),
                'type': 'success',
                'sticky': False,
            },
        }
