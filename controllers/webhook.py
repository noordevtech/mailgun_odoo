# -*- coding: utf-8 -*-
import hashlib
import hmac
import json
import logging
from datetime import datetime

from odoo import http
from odoo.http import request, Response

_logger = logging.getLogger(__name__)

MAILGUN_PARAM_SIGNING_KEY = 'mailgun.webhook_signing_key'


class MailgunWebhookController(http.Controller):
    """
    Handles incoming webhook POSTs from Mailgun.
    Endpoint: POST /mailgun/webhook
    """

    @http.route('/mailgun/webhook', type='http', auth='none', methods=['POST'], csrf=False)
    def mailgun_webhook(self, **kwargs):
        """
        Receive and process a Mailgun webhook event.

        Mailgun sends a JSON body with the structure:
        {
          "signature": { "timestamp": "...", "token": "...", "signature": "..." },
          "event-data": {
            "event": "delivered" | "opened" | "complained" | "bounced" | "failed" | ...,
            "recipient": "user@example.com",
            "timestamp": 1234567890.123,
            "message": { "headers": { "message-id": "<...@mailgun.org>" } },
            ...
          }
        }
        """
        try:
            body = json.loads(request.httprequest.get_data(as_text=True))
        except Exception:
            _logger.error('Mailgun webhook: failed to parse JSON body.')
            return Response('Bad Request', status=400)

        # ── Signature verification ──────────────────────────────────────────
        if not self._verify_signature(body):
            _logger.warning('Mailgun webhook: signature verification failed. Rejecting request.')
            return Response('Forbidden', status=403)

        # ── Extract event data ──────────────────────────────────────────────
        event_data_raw = body.get('event-data', {})
        event_type_raw = event_data_raw.get('event', '')

        # Map Mailgun event names to our selection values
        event_map = {
            'accepted': 'accepted',
            'delivered': 'delivered',
            'opened': 'opened',
            'clicked': 'clicked',
            'complained': 'complained',
            'bounced': 'bounced',
            'failed': 'failed',
            'unsubscribed': 'unsubscribed',
        }
        event_type = event_map.get(event_type_raw)
        if not event_type:
            _logger.info('Mailgun webhook: unknown event type "%s", skipping.', event_type_raw)
            return Response(
                json.dumps({'status': 'ignored'}),
                status=200,
                content_type='application/json',
            )

        recipient = event_data_raw.get('recipient', '')
        timestamp_unix = event_data_raw.get('timestamp')
        try:
            timestamp = datetime.utcfromtimestamp(float(timestamp_unix)) if timestamp_unix else datetime.utcnow()
        except (TypeError, ValueError):
            timestamp = datetime.utcnow()

        # Extract Message-ID from nested headers
        message_headers = event_data_raw.get('message', {}).get('headers', {})
        message_id = message_headers.get('message-id', '').strip('<> ')

        raw_payload = json.dumps(body, indent=2)

        event_record_data = {
            'event_type': event_type,
            'recipient': recipient,
            'timestamp': timestamp,
            'message_id': message_id,
            'raw_payload': raw_payload,
        }

        # Use sudo() since this endpoint has no auth
        try:
            request.env['mailgun.email.event'].sudo().create_from_webhook(event_record_data)
        except Exception as e:
            _logger.exception('Mailgun webhook: error creating event record: %s', e)
            return Response('Internal Server Error', status=500)

        _logger.info(
            'Mailgun webhook processed: event=%s recipient=%s message_id=%s',
            event_type, recipient, message_id,
        )
        return Response(
            json.dumps({'status': 'ok'}),
            status=200,
            content_type='application/json',
        )

    # ── Private helpers ─────────────────────────────────────────────────────

    def _verify_signature(self, body):
        """
        Verify the Mailgun webhook HMAC-SHA256 signature.
        See: https://documentation.mailgun.com/en/latest/user_manual.html#webhooks-1
        """
        signing_key = request.env['ir.config_parameter'].sudo().get_param(
            MAILGUN_PARAM_SIGNING_KEY
        )
        if not signing_key:
            _logger.warning(
                'Mailgun webhook signing key not configured — skipping verification. '
                'Please set it in Settings → Mailgun.'
            )
            return True  # Allow through but warn; admin should configure the key

        sig_block = body.get('signature', {})
        timestamp = str(sig_block.get('timestamp', ''))
        token = str(sig_block.get('token', ''))
        signature = str(sig_block.get('signature', ''))

        value = (timestamp + token).encode('utf-8')
        expected = hmac.new(
            signing_key.encode('utf-8'), value, hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(expected, signature)
