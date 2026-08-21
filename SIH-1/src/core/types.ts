/**
 * Represents an email recipient either as a raw email string or an object with an optional display name.
 */
export type EmailAddress = string | { name?: string; email: string };

/**
 * Flexible input type for recipients allowing single items or arrays.
 */
export type EmailRecipientsInput = EmailAddress | EmailAddress[];

/**
 * Normalized representation of an email recipient.
 */
export interface NormalizedEmailAddress {
  email: string;
  name?: string;
}

/**
 * Email attachment specification supporting memory buffers, file paths, and inline CID references.
 */
export interface EmailAttachment {
  filename: string;
  content?: Buffer | string;
  path?: string;
  contentType?: string;
  cid?: string;
  encoding?: string;
}

/**
 * Template configuration for dynamic HTML generation.
 */
export interface EmailTemplateConfig {
  name: string;
  data: Record<string, unknown>;
  layout?: string;
}

/**
 * Email message input payload supplied to the service.
 */
export interface EmailMessage {
  to: EmailRecipientsInput;
  from?: EmailAddress;
  cc?: EmailRecipientsInput;
  bcc?: EmailRecipientsInput;
  replyTo?: EmailAddress;
  subject: string;
  text?: string;
  html?: string;
  template?: EmailTemplateConfig;
  attachments?: EmailAttachment[];
  headers?: Record<string, string>;
  tags?: Record<string, string>;
}

/**
 * Normalized email message with all templates rendered and recipients structured.
 */
export interface NormalizedEmailMessage {
  to: NormalizedEmailAddress[];
  from: NormalizedEmailAddress;
  cc?: NormalizedEmailAddress[];
  bcc?: NormalizedEmailAddress[];
  replyTo?: NormalizedEmailAddress;
  subject: string;
  text?: string;
  html: string;
  attachments?: EmailAttachment[];
  headers?: Record<string, string>;
  tags?: Record<string, string>;
}

/**
 * Structured result returned upon successful dispatch of an email.
 */
export interface SendEmailResult {
  success: boolean;
  messageId: string;
  provider: string;
  timestamp: Date;
  recipientCount: number;
  rawResponse?: unknown;
}

/**
 * Custom error type distinguishing transient network failures from permanent client/config errors.
 */
export class EmailProviderError extends Error {
  public readonly isTransient: boolean;
  public readonly provider: string;
  public readonly statusCode?: number;
  public readonly originalError?: unknown;

  constructor(options: {
    message: string;
    provider: string;
    isTransient?: boolean;
    statusCode?: number;
    originalError?: unknown;
  }) {
    super(options.message);
    this.name = 'EmailProviderError';
    this.provider = options.provider;
    this.isTransient = options.isTransient ?? false;
    this.statusCode = options.statusCode;
    this.originalError = options.originalError;
    Object.setPrototypeOf(this, EmailProviderError.prototype);
  }
}
