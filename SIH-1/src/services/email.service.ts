import {
  IEmailProvider,
  IEmailService,
  ITemplateEngine,
  ILogger,
} from '../core/interfaces.js';
import {
  EmailMessage,
  NormalizedEmailMessage,
  SendEmailResult,
  NormalizedEmailAddress,
} from '../core/types.js';
import { AppConfig, getConfig } from '../config/env.js';
import { EmailProviderFactory } from '../providers/provider.factory.js';
import { TemplateEngine } from '../templates/template.engine.js';
import { ConsoleLogger } from '../utils/logger.js';
import {
  validateEmailMessage,
  normalizeEmailAddress,
  normalizeRecipients,
} from '../utils/validator.js';
import { withRetry } from '../utils/retry.js';

export interface EmailServiceOptions {
  provider?: IEmailProvider;
  templateEngine?: ITemplateEngine;
  logger?: ILogger;
  config?: AppConfig;
}

export class EmailService implements IEmailService {
  private provider: IEmailProvider;
  private templateEngine: ITemplateEngine;
  private logger: ILogger;
  private config: AppConfig;

  constructor(options: EmailServiceOptions = {}) {
    this.config = options.config || getConfig();
    this.logger = options.logger || new ConsoleLogger(this.config.LOG_LEVEL);
    this.provider = options.provider || EmailProviderFactory.create(this.config);
    this.templateEngine = options.templateEngine || new TemplateEngine();
  }

  public getProvider(): IEmailProvider {
    return this.provider;
  }

  public getTemplateEngine(): ITemplateEngine {
    return this.templateEngine;
  }

  /**
   * Performs connection and credential health checks on the underlying provider.
   */
  public async verifyConnection(): Promise<boolean> {
    if (this.provider.verifyConnection) {
      return this.provider.verifyConnection();
    }
    return true;
  }

  /**
   * Main entry point to compile, validate, and securely dispatch transactional emails with automatic retry handling.
   */
  public async send(rawMessage: EmailMessage): Promise<SendEmailResult> {
    const startTime = Date.now();

    // 1. Strict payload validation
    const message = validateEmailMessage(rawMessage);

    // 2. Normalization of recipients
    const toRecipients = normalizeRecipients(message.to)!;
    const ccRecipients = normalizeRecipients(message.cc);
    const bccRecipients = normalizeRecipients(message.bcc);
    const replyToRecipient = message.replyTo ? normalizeEmailAddress(message.replyTo) : undefined;

    // 3. Sender resolution (fall back to system defaults)
    const fromRecipient: NormalizedEmailAddress = message.from
      ? normalizeEmailAddress(message.from)
      : {
          email: this.config.EMAIL_FROM_ADDRESS,
          name: this.config.EMAIL_FROM_NAME,
        };

    // 4. Dynamic HTML template compilation
    let compiledHtml = message.html || '';
    if (message.template) {
      this.logger.debug(`Rendering template "${message.template.name}"`, {
        template: message.template.name,
      });

      compiledHtml = await this.templateEngine.render(
        message.template.name,
        message.template.data,
        message.template.layout
      );
    }

    const normalizedMessage: NormalizedEmailMessage = {
      to: toRecipients,
      from: fromRecipient,
      cc: ccRecipients,
      bcc: bccRecipients,
      replyTo: replyToRecipient,
      subject: message.subject,
      text: message.text,
      html: compiledHtml,
      attachments: message.attachments,
      headers: message.headers,
      tags: message.tags,
    };

    const recipientCount =
      normalizedMessage.to.length +
      (normalizedMessage.cc?.length || 0) +
      (normalizedMessage.bcc?.length || 0);

    this.logger.info(`Dispatching email "${normalizedMessage.subject}" via [${this.provider.name}]`, {
      provider: this.provider.name,
      recipients: normalizedMessage.to.map((r) => r.email),
      recipientCount,
      hasAttachments: Boolean(normalizedMessage.attachments && normalizedMessage.attachments.length > 0),
    });

    // 5. Execute with exponential backoff retry policy
    try {
      const result = await withRetry(
        () => this.provider.send(normalizedMessage),
        {
          maxRetries: this.config.EMAIL_MAX_RETRIES,
          baseDelayMs: this.config.EMAIL_RETRY_BASE_DELAY_MS,
          maxDelayMs: this.config.EMAIL_RETRY_MAX_DELAY_MS,
          logger: this.logger,
        }
      );

      const elapsedMs = Date.now() - startTime;

      this.logger.info(`Email successfully sent: [MessageID: ${result.messageId}] (${elapsedMs}ms)`, {
        messageId: result.messageId,
        provider: result.provider,
        recipientCount: result.recipientCount,
        durationMs: elapsedMs,
      });

      return result;
    } catch (error) {
      const elapsedMs = Date.now() - startTime;
      this.logger.error(`Failed to send email after retry attempts (${elapsedMs}ms)`, error, {
        subject: normalizedMessage.subject,
        provider: this.provider.name,
        durationMs: elapsedMs,
      });
      throw error;
    }
  }
}
