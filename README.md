# mailgun_odoo — Mailgun Email Integration for Odoo 19

> Send all Odoo emails via **Mailgun SMTP** and track delivery, opens, and spam events in real time.

---

## Features

| Feature | Description |
|---|---|
| 📤 Mailgun SMTP sending | Routes all Odoo outgoing emails through `smtp.mailgun.org:587` (STARTTLS) |
| ✅ Delivery tracking | Receives `delivered` webhook events from Mailgun |
| 👁️ Open tracking | Receives `opened` events; fires an Odoo bell notification + chatter note to the sender |
| 🚫 Spam/Complaint tracking | Receives `complained` events |
| ↩️ Bounce tracking | Receives `bounced` and `failed` events |
| 🔐 Webhook security | HMAC-SHA256 signature verification on every incoming webhook |
| 📋 Event log | Dedicated **Mailgun Events** list in Technical → Email → Mailgun |

---

## Installation

1. Copy the `mailgun_odoo` folder into your Odoo `addons` path.
2. Restart Odoo with database update:
   ```bash
   python odoo-bin -u mailgun_odoo -d <your_database>
   ```
3. In the Odoo **Apps** list, search for **"Mailgun"** and click **Install**.

---

## Configuration

### Step 1 — Enter Mailgun credentials

1. Go to **Settings → Mailgun** (scroll down or use the search bar).
2. Fill in:
   - **SMTP Username** — `postmaster@mg.yourdomain.com`
   - **SMTP Password** — from *Mailgun Dashboard → Domain Settings → SMTP credentials*
   - **API Key** — your Mailgun Private API key (`key-...`)
   - **Sending Domain** — e.g. `mg.yourdomain.com`
   - **Webhook Signing Key** — from *Mailgun Dashboard → Webhooks → HTTP webhook signing key*
3. Click **Save**.
4. Click **Test SMTP Connection** to verify credentials.

### Step 2 — Configure Mailgun webhooks

In your **Mailgun Dashboard → Sending → Domains → `<your-domain>` → Webhooks**:

Set the following URL for these event types:
```
https://<your-odoo-domain>/mailgun/webhook
```

Enable these events:
- ✅ `delivered`
- ✅ `opened`
- ✅ `complained`
- ✅ `bounced`
- ✅ `failed`

> **Important:** Your Odoo instance must be accessible from the internet for Mailgun to deliver webhooks.

### Step 3 — Set the Outgoing Mail Server priority

1. Go to **Settings → Technical → Outgoing Mail Servers**.
2. Open **Mailgun SMTP** and ensure it has the **lowest sequence number** (highest priority).
3. Remove or disable any other outgoing mail servers you don't want to use.

---

## Event Log

View all tracked email events at:

**Settings → Technical → Email → Mailgun → Email Events**

Color codes:
- 🟢 Green — `delivered`, `opened`, `accepted`
- 🔴 Red — `complained`, `bounced`, `failed`
- 🟡 Yellow — `unsubscribed`, `clicked`

---

## Open Notifications

When a customer opens an email sent from Odoo:
1. A **chatter note** is posted on the source record (e.g. the sale order or customer): *"👁️ Customer opened your email"*
2. A **live Odoo notification** (bell icon) is sent to the email's author.

> Requires that Mailgun **Open Tracking** is enabled for your domain (*Mailgun Dashboard → Domains → Tracking Settings → Opens*).

---

## Security

- Webhook endpoint: `POST /mailgun/webhook` — no Odoo session required.
- Every request is verified using **HMAC-SHA256** against the Mailgun webhook signing key.
- If the signing key is not configured, requests are allowed through with a warning logged.

---

## Requirements

- Odoo 19 (Community or Enterprise)
- A [Mailgun](https://www.mailgun.com/) account with a verified sending domain
- A publicly accessible Odoo URL for webhook delivery
