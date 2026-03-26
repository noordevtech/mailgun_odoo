# -*- coding: utf-8 -*-
from odoo import models, fields
from odoo.addons.mail.tools.discuss import Store


class MailMessage(models.Model):
    """Extend mail.message with a Mailgun delivery tracking status field."""

    _inherit = 'mail.message'

    mailgun_status = fields.Selection(
        selection=[
            ('sent', 'Sent'),
            ('delivered', 'Delivered'),
            ('opened', 'Opened'),
            ('clicked', 'Clicked'),
            ('complained', 'Complained (Spam)'),
            ('bounced', 'Bounced'),
            ('failed', 'Failed'),
        ],
        string='Mailgun Status',
        index=True,
        help='The last known Mailgun delivery status for this email.',
    )

    def _to_store_defaults(self, target: Store.Target):
        """Include mailgun_status in the data sent to the OWL frontend store."""
        defaults = super()._to_store_defaults(target)
        defaults.append('mailgun_status')
        return defaults

