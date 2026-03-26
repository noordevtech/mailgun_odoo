# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
import logging

_logger = logging.getLogger(__name__)


class MailgunEmailEvent(models.Model):
    """Tracks email events received from Mailgun webhooks."""

    _name = 'mailgun.email.event'
    _description = 'Mailgun Email Event'
    _order = 'timestamp desc'
    _rec_name = 'recipient'

    name = fields.Char(
        string='Mailgun Message-ID',
        index=True,
        help='The Message-ID header value used to correlate events to outgoing emails.',
    )
    mail_message_id = fields.Many2one(
        'mail.message',
        string='Odoo Message',
        index=True,
        ondelete='set null',
        help='The Odoo mail.message record this event relates to.',
    )
    event_type = fields.Selection(
        selection=[
            ('accepted', 'Accepted'),
            ('delivered', 'Delivered'),
            ('opened', 'Opened'),
            ('clicked', 'Clicked'),
            ('complained', 'Complained (Spam)'),
            ('bounced', 'Bounced'),
            ('failed', 'Failed'),
            ('unsubscribed', 'Unsubscribed'),
        ],
        string='Event Type',
        required=True,
        index=True,
    )
    recipient = fields.Char(
        string='Recipient',
        index=True,
        help='The email address of the recipient.',
    )
    timestamp = fields.Datetime(
        string='Event Time',
        index=True,
    )
    raw_payload = fields.Text(
        string='Raw Payload',
        help='Full JSON payload received from Mailgun for debugging.',
    )
    res_model = fields.Char(
        string='Related Model',
        help='The Odoo model of the document this email was sent from.',
    )
    res_id = fields.Integer(
        string='Related Record ID',
        help='The ID of the document this email was sent from.',
    )

    def _get_event_icon(self):
        icons = {
            'accepted': '📨',
            'delivered': '✅',
            'opened': '👁️',
            'clicked': '🖱️',
            'complained': '🚫',
            'bounced': '↩️',
            'failed': '❌',
            'unsubscribed': '🔕',
        }
        return icons.get(self.event_type, '📧')

    # Status priority: higher index = more informative (never go "backwards")
    STATUS_PRIORITY = ['sent', 'delivered', 'opened', 'clicked', 'complained', 'bounced', 'failed']

    @api.model
    def create_from_webhook(self, event_data):
        """
        Create a mailgun.email.event record from a parsed webhook payload.
        Also updates mailgun_status on the linked mail.message.
        """
        message_id = event_data.get('message_id', '').strip('<> ')
        mail_message = self.env['mail.message'].search(
            [('message_id', 'like', message_id)], limit=1
        ) if message_id else self.env['mail.message']

        res_model = mail_message.model if mail_message else False
        res_id = mail_message.res_id if mail_message else False
        event_type = event_data.get('event_type', 'delivered')

        event = self.create({
            'name': message_id,
            'mail_message_id': mail_message.id if mail_message else False,
            'event_type': event_type,
            'recipient': event_data.get('recipient', ''),
            'timestamp': event_data.get('timestamp'),
            'raw_payload': event_data.get('raw_payload', ''),
            'res_model': res_model,
            'res_id': res_id,
        })

        # Map event_type → mailgun_status (unsubscribed/accepted have no status)
        EVENT_TO_STATUS = {
            'accepted': 'sent',
            'delivered': 'delivered',
            'opened': 'opened',
            'clicked': 'clicked',
            'complained': 'complained',
            'bounced': 'bounced',
            'failed': 'failed',
        }
        new_status = EVENT_TO_STATUS.get(event_type)
        if mail_message and new_status:
            current = mail_message.mailgun_status
            current_priority = self.STATUS_PRIORITY.index(current) if current in self.STATUS_PRIORITY else -1
            new_priority = self.STATUS_PRIORITY.index(new_status) if new_status in self.STATUS_PRIORITY else -1
            if new_priority > current_priority:
                mail_message.sudo().write({'mailgun_status': new_status})

        if event_type == 'opened':
            event._notify_email_opened(mail_message)

        return event


    def _notify_email_opened(self, mail_message):
        """
        Send an Odoo internal notification when a customer opens an email.
        Posts a chatter note and sends a bus notification to the message author.
        """
        if not mail_message:
            return

        recipient = self.recipient or _('Unknown')
        icon = '👁️'
        note_body = _(
            '%(icon)s <b>Email Opened</b><br/>'
            'Your email was opened by <b>%(recipient)s</b>.',
            icon=icon,
            recipient=recipient,
        )

        # Post a chatter note on the source record
        if mail_message.model and mail_message.res_id:
            try:
                target_record = self.env[mail_message.model].browse(mail_message.res_id)
                if target_record.exists() and hasattr(target_record, 'message_post'):
                    target_record.message_post(
                        body=note_body,
                        message_type='comment',
                        subtype_xmlid='mail.mt_note',
                    )
            except Exception as e:
                _logger.warning('Mailgun: could not post chatter note: %s', e)

        # Send a real-time bus notification to the original message author
        author_partner = mail_message.author_id
        if author_partner:
            try:
                self.env['bus.bus']._sendone(
                    author_partner,
                    'simple_notification',
                    {
                        'title': _('Email Opened'),
                        'message': _(
                            '%(recipient)s opened your email.',
                            recipient=recipient,
                        ),
                        'type': 'info',
                    },
                )
            except Exception as e:
                _logger.warning('Mailgun: could not send bus notification: %s', e)
