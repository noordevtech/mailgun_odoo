# -*- coding: utf-8 -*-
{
    'name': 'Mailgun Email Integration',
    'version': '19.0.1.0.0',
    'category': 'Discuss',
    'summary': 'Send via Mailgun SMTP & track delivery/open/spam events in the chatter',
    'description': """
Mailgun Email Integration for Odoo 19
======================================
Features:
- Configure Odoo to send emails through Mailgun SMTP (smtp.mailgun.org)
- Receive real-time email events via Mailgun webhooks: delivered, opened, complained (spam), bounced
- Show email tracking status badge (Sent/Delivered/Opened/Spam/Bounced) directly in the chatter
- Receive an Odoo internal notification (bell icon + chatter note) when a customer opens your email
    """,
    'author': 'Mailgun Odoo',
    'depends': ['mail', 'base_setup'],
    'data': [
        'security/ir.model.access.csv',
        'data/mailgun_mail_server.xml',
        'views/res_config_settings_views.xml',
        'views/mailgun_event_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'mailgun_odoo/static/src/css/mailgun.css',
            'mailgun_odoo/static/src/xml/mailgun_chatter_status.xml',
            'mailgun_odoo/static/src/js/mailgun_chatter_status.js',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
