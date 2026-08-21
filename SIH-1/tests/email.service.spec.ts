import { describe, it, expect, beforeEach } from 'vitest';
import { EmailService } from '../src/services/email.service.js';
import { MockEmailProvider } from '../src/providers/mock.provider.js';
import { TemplateEngine } from '../src/templates/template.engine.js';
import { ConsoleLogger } from '../src/utils/logger.js';
import { AppConfig } from '../src/config/env.js';

describe('EmailService', () => {
  let mockProvider: MockEmailProvider;
  let templateEngine: TemplateEngine;
  let emailService: EmailService;

  const testConfig: AppConfig = {
    NODE_ENV: 'test',
    EMAIL_PROVIDER: 'mock',
    EMAIL_FROM_ADDRESS: 'system@mytestapp.com',
    EMAIL_FROM_NAME: 'Test System',
    EMAIL_MAX_RETRIES: 2,
    EMAIL_RETRY_BASE_DELAY_MS: 5,
    EMAIL_RETRY_MAX_DELAY_MS: 20,
    LOG_LEVEL: 'error',
    SMTP_SECURE: false,
    SMTP_POOL: true,
    SMTP_MAX_CONNECTIONS: 5,
  };

  beforeEach(() => {
    mockProvider = new MockEmailProvider();
    templateEngine = new TemplateEngine();
    emailService = new EmailService({
      provider: mockProvider,
      templateEngine,
      logger: new ConsoleLogger('error'),
      config: testConfig,
    });
  });

  it('sends simple email with normalized recipients and default sender identity', async () => {
    const result = await emailService.send({
      to: 'recipient@example.com',
      subject: 'Hello World',
      text: 'Simple plain text body',
    });

    expect(result.success).toBe(true);
    expect(result.provider).toBe('mock');
    expect(mockProvider.sentMessages).toHaveLength(1);

    const sent = mockProvider.sentMessages[0];
    expect(sent.to).toEqual([{ email: 'recipient@example.com' }]);
    expect(sent.from).toEqual({ email: 'system@mytestapp.com', name: 'Test System' });
    expect(sent.subject).toBe('Hello World');
    expect(sent.text).toBe('Simple plain text body');
  });

  it('correctly parses object recipient, CC, BCC, and custom sender', async () => {
    await emailService.send({
      from: { name: 'Admin', email: 'admin@custom.com' },
      to: [{ name: 'User One', email: 'user1@example.com' }],
      cc: 'manager@example.com',
      bcc: ['audit@example.com', { name: 'Compliance', email: 'compliance@example.com' }],
      subject: 'Quarterly Report',
      html: '<h1>Report Ready</h1>',
    });

    const sent = mockProvider.sentMessages[0];
    expect(sent.from).toEqual({ name: 'Admin', email: 'admin@custom.com' });
    expect(sent.to).toEqual([{ name: 'User One', email: 'user1@example.com' }]);
    expect(sent.cc).toEqual([{ email: 'manager@example.com' }]);
    expect(sent.bcc).toEqual([
      { email: 'audit@example.com' },
      { name: 'Compliance', email: 'compliance@example.com' },
    ]);
  });

  it('renders dynamic template and injects variables into HTML body', async () => {
    templateEngine.registerTemplate(
      'notification',
      '<h2>Hello {{name}}</h2><p>Your order #{{orderId}} is confirmed.</p>'
    );

    await emailService.send({
      to: 'customer@example.com',
      subject: 'Order Confirmation',
      template: {
        name: 'notification',
        data: {
          name: 'Sarah',
          orderId: 'ORD-9988',
        },
      },
    });

    const sent = mockProvider.sentMessages[0];
    expect(sent.html).toBe('<h2>Hello Sarah</h2><p>Your order #ORD-9988 is confirmed.</p>');
  });

  it('transfers buffer attachments correctly', async () => {
    const testBuffer = Buffer.from('Hello attachment', 'utf-8');

    await emailService.send({
      to: 'files@example.com',
      subject: 'File delivery',
      text: 'Please find attached document.',
      attachments: [
        {
          filename: 'doc.txt',
          content: testBuffer,
          contentType: 'text/plain',
        },
      ],
    });

    const sent = mockProvider.sentMessages[0];
    expect(sent.attachments).toHaveLength(1);
    expect(sent.attachments![0].filename).toBe('doc.txt');
    expect(sent.attachments![0].content).toEqual(testBuffer);
  });

  it('fails input validation on invalid email address format', async () => {
    await expect(
      emailService.send({
        to: 'not-an-email',
        subject: 'Test',
        text: 'Hello',
      })
    ).rejects.toThrow('[EmailValidationError]');
  });

  it('fails input validation when subject is empty string', async () => {
    await expect(
      emailService.send({
        to: 'valid@example.com',
        subject: '   ',
        text: 'Hello',
      })
    ).rejects.toThrow('[EmailValidationError]');
  });

  it('fails input validation when neither text, html, nor template is provided', async () => {
    await expect(
      emailService.send({
        to: 'valid@example.com',
        subject: 'No Content',
      })
    ).rejects.toThrow('[EmailValidationError]');
  });

  it('retries when transient failure occurs and succeeds upon recovery', async () => {
    // Simulate 2 transient failures, then 3rd attempt succeeds
    mockProvider.simulateFailures(2);

    const result = await emailService.send({
      to: 'retry.target@example.com',
      subject: 'Retry Test',
      text: 'Testing retry behavior',
    });

    expect(result.success).toBe(true);
    expect(mockProvider.sentMessages).toHaveLength(1);
  });
});
