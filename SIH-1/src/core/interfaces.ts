import { EmailMessage, NormalizedEmailMessage, SendEmailResult } from './types.js';

/**
 * Standard interface for all email delivery provider adapters.
 */
export interface IEmailProvider {
  /**
   * Unique name of the provider adapter (e.g., 'smtp', 'resend', 'sendgrid', 'mock').
   */
  readonly name: string;

  /**
   * Dispatches the normalized email message to the provider's API or SMTP relay.
   * @param message The pre-validated and compiled email message.
   */
  send(message: NormalizedEmailMessage): Promise<SendEmailResult>;

  /**
   * Optional health-check or connection verification method.
   */
  verifyConnection?(): Promise<boolean>;
}

/**
 * Interface for dynamic HTML template rendering engines.
 */
export interface ITemplateEngine {
  /**
   * Renders a named template with dynamic context data.
   */
  render(templateName: string, data: Record<string, unknown>, layout?: string): Promise<string>;

  /**
   * Renders an inline template string with dynamic context data.
   */
  renderString(templateContent: string, data: Record<string, unknown>): string;

  /**
   * Registers an in-memory template.
   */
  registerTemplate(name: string, content: string): void;
}

/**
 * Structured logging contract.
 */
export interface ILogger {
  debug(message: string, meta?: Record<string, unknown>): void;
  info(message: string, meta?: Record<string, unknown>): void;
  warn(message: string, meta?: Record<string, unknown>): void;
  error(message: string, error?: unknown, meta?: Record<string, unknown>): void;
}

/**
 * Email service orchestration interface.
 */
export interface IEmailService {
  /**
   * Sends an email message after validation, template rendering, and applying retry policy.
   */
  send(message: EmailMessage): Promise<SendEmailResult>;

  /**
   * Returns the currently configured provider adapter.
   */
  getProvider(): IEmailProvider;
}
