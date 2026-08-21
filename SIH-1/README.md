# Modular Email Service

A production-grade, enterprise-ready, decoupled, and extensible email-sending service built with **Node.js**, **TypeScript**, and the **Adapter Pattern**.

---

## 🌟 Key Architecture & Features

- **Decoupled Adapter Architecture (`IEmailProvider`)**: Seamlessly switch between **SMTP (Nodemailer)**, **Resend**, **SendGrid**, and an **In-Memory Mock Provider** without changing a single line of business logic.
- **Failover & Resilience (Exponential Backoff + Jitter)**: Automatically recovers from transient network drops and rate limits (429/5xx) while failing fast on permanent client errors.
- **Strict Startup & Runtime Validation**: Validates environment variables and email payloads using **Zod** and RFC 5322 regex rules.
- **Dynamic HTML Templating Engine**: Built-in template engine supporting file views, layouts, safe HTML escaping, conditional rendering (`#if`, `#unless`), and loops (`#each`).
- **Flexible Attachment Handling**: Unified support for memory `Buffer`s, local file paths, streams, custom content types, and inline `CID` images.
- **Structured JSON Logging**: Standardized logs with timestamps, log levels, error stack traces, and audit metadata.
- **Mock Testing Suite**: Full unit and integration test suite with `vitest` without sending live emails or consuming external API credits.

---

## 📐 Architectural Diagram

```
+-------------------------------------------------------------------------+
|                              Application Logic                          |
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                            EmailService                                 |
|  - Input Validation (Zod & RFC 5322 regex)                              |
|  - Template Engine Integration (Handlebars / dynamic placeholders)      |
|  - Resilience: Exponential Backoff & Jitter Retry Mechanism            |
|  - Structured Logging & Audit Tracing (Logger interface)               |
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                        <<interface>> IEmailProvider                     |
|  + send(message: NormalizedEmailMessage): Promise<SendEmailResult>      |
|  + verifyConnection(): Promise<boolean>                                 |
+------------------+------------------+-----------------+-----------------+
                   |                  |                 |                 |
                   v                  v                 v                 v
           +---------------+  +---------------+  +------------+   +--------------+
           | SmtpProvider  |  | ResendProvider|  |SendGridProv|   | MockProvider |
           +---------------+  +---------------+  +------------+   +--------------+
```

---

## 🚀 Quick Start

### 1. Installation

```bash
npm install
```

### 2. Configure Environment Variables

Create a `.env` file in the project root based on `.env.example`:

```bash
cp .env.example .env
```

Set `EMAIL_PROVIDER` to your preferred provider:
- `mock` (Default for local development & CI)
- `smtp` (Nodemailer: Gmail, AWS SES SMTP, Mailtrap, Postmark)
- `resend` (Resend HTTP REST API)
- `sendgrid` (Twilio SendGrid v3 API)

---

## ⚙️ Environment Variables Reference

```env
# General
NODE_ENV=development
EMAIL_PROVIDER=mock                # "smtp" | "resend" | "sendgrid" | "mock"
EMAIL_FROM_ADDRESS=noreply@example.com
EMAIL_FROM_NAME="My Application"
EMAIL_REPLY_TO=support@example.com

# SMTP Provider (Required if EMAIL_PROVIDER=smtp)
SMTP_HOST=smtp.mailtrap.io
SMTP_PORT=587
SMTP_SECURE=false
SMTP_USER=my_smtp_user
SMTP_PASS=my_smtp_password
SMTP_POOL=true
SMTP_MAX_CONNECTIONS=5

# Resend Provider (Required if EMAIL_PROVIDER=resend)
RESEND_API_KEY=re_123456789abcdef

# SendGrid Provider (Required if EMAIL_PROVIDER=sendgrid)
SENDGRID_API_KEY=SG.123456789abcdef

# Resilience & Retries
EMAIL_MAX_RETRIES=3
EMAIL_RETRY_BASE_DELAY_MS=1000
EMAIL_RETRY_MAX_DELAY_MS=10000

# Logging ("debug" | "info" | "warn" | "error")
LOG_LEVEL=info
```

---

## 💻 Code Examples

### 1. Basic Usage with Dynamic Template

```typescript
import { EmailService } from './services/email.service.js';

const emailService = new EmailService();

await emailService.send({
  to: {
    name: 'Alice Johnson',
    email: 'alice@example.com',
  },
  subject: 'Welcome to our Platform!',
  template: {
    name: 'welcome',
    layout: 'layout',
    data: {
      name: 'Alice',
      appName: 'Our Application',
      companyName: 'Our Organization',
      activationUrl: 'https://app.example.com/activate?token=xyz123',
      supportEmail: 'support@example.com',
      currentYear: new Date().getFullYear(),
      features: ['High Throughput', 'Smart Retries', 'Custom Templates'],
    },
  },
});
```

### 2. Sending Email with Buffer and File Attachments

```typescript
import { EmailService } from './services/email.service.js';

const emailService = new EmailService();

const pdfBuffer = Buffer.from('PDF file binary content...', 'utf-8');

await emailService.send({
  to: ['billing@client.com', { name: 'Accounts', email: 'ap@client.com' }],
  cc: 'cfo@client.com',
  subject: 'Invoice #INV-2026-001',
  html: '<p>Please find attached your invoice.</p>',
  attachments: [
    {
      filename: 'invoice-2026.pdf',
      content: pdfBuffer,
      contentType: 'application/pdf',
    },
    {
      filename: 'receipt.csv',
      path: './files/receipt.csv', // Reads directly from file path
    },
  ],
});
```

### 3. Executing Unit Tests with `MockEmailProvider`

```typescript
import { describe, it, expect } from 'vitest';
import { EmailService, MockEmailProvider } from 'modular-email-service';

describe('User Registration Email', () => {
  it('dispatches welcome email upon registration', async () => {
    const mockProvider = new MockEmailProvider();
    const emailService = new EmailService({ provider: mockProvider });

    await emailService.send({
      to: 'newuser@example.com',
      subject: 'Welcome!',
      text: 'Thanks for signing up.',
    });

    expect(mockProvider.sentMessages).toHaveLength(1);
    expect(mockProvider.sentMessages[0].to[0].email).toBe('newuser@example.com');
  });
});
```

---

## 🛠️ Adding a New Provider Adapter

To add a new email delivery provider (e.g., AWS SES SDK, Mailgun, Postmark):

1. Create a new file `src/providers/your-provider.provider.ts`:
```typescript
import { IEmailProvider } from '../core/interfaces.js';
import { NormalizedEmailMessage, SendEmailResult } from '../core/types.js';

export class CustomEmailProvider implements IEmailProvider {
  public readonly name = 'custom';

  public async send(message: NormalizedEmailMessage): Promise<SendEmailResult> {
    // Call external SDK or REST API
    return {
      success: true,
      messageId: 'custom-id-123',
      provider: this.name,
      timestamp: new Date(),
      recipientCount: message.to.length,
    };
  }
}
```

2. Pass it directly into `EmailService`:
```typescript
const emailService = new EmailService({
  provider: new CustomEmailProvider(),
});
```

---

## 🧪 Testing & Verification

Run the test suite:
```bash
npm test
```

Run working example scripts:
```bash
npm run example:welcome
npm run example:attachment
```

Build the TypeScript distribution:
```bash
npm run build
```
