/** @odoo-module **/
/**
 * Mailgun Chatter Status Badge
 *
 * Patches the OWL Message component to display a Mailgun email tracking
 * status badge (Sent / Delivered / Opened / Spam / Bounced / Failed)
 * directly below the message content in the chatter.
 */

import { Message } from "@mail/core/common/message";
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";

// ── Status meta (label + icon + CSS class) ─────────────────────────────────

const MAILGUN_STATUS_META = {
    sent: {
        label: _t("Sent"),
        icon: "fa-paper-plane-o",
        cls: "mailgun-status-sent",
    },
    delivered: {
        label: _t("Delivered"),
        icon: "fa-check-circle",
        cls: "mailgun-status-delivered",
    },
    opened: {
        label: _t("Opened"),
        icon: "fa-eye",
        cls: "mailgun-status-opened",
    },
    clicked: {
        label: _t("Clicked"),
        icon: "fa-mouse-pointer",
        cls: "mailgun-status-clicked",
    },
    complained: {
        label: _t("Spam"),
        icon: "fa-ban",
        cls: "mailgun-status-complained",
    },
    bounced: {
        label: _t("Bounced"),
        icon: "fa-reply",
        cls: "mailgun-status-bounced",
    },
    failed: {
        label: _t("Failed"),
        icon: "fa-times-circle",
        cls: "mailgun-status-failed",
    },
};

// ── Patch the Message component ─────────────────────────────────────────────

patch(Message.prototype, {
    /**
     * Returns the mailgun_status string from the message record data,
     * or null if none exists / this is not an outgoing email.
     */
    get mailgunStatus() {
        return this.message?.mailgun_status || null;
    },

    /**
     * Returns the metadata for the current mailgun status.
     */
    get mailgunStatusMeta() {
        return this.mailgunStatus ? MAILGUN_STATUS_META[this.mailgunStatus] : null;
    },
});
