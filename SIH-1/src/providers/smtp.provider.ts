import nodemailer, { Transporter } from 'nodemailer';
import { IEmailProvider } from '../core/interfaces.js';
import {
  NormalizedEmailMessage,
  SendEmailResult,
  EmailProviderError,
  NormalizedEmailAddress,
} from '../core/types.js';

export interface SmtpProviderOptions {
  host: string;
  port: number;
  secure?: boolean;
  auth: {
    user: string;
    pass: string;
  };
  pool?: boolean;
  maxConnections?: number;
}

export class SmtpEmailProvider implements IEmailProvider {
  public readonly name = 'smtp';
  private transporter: Transporter;

  constructor(options: SmtpProviderOptions) {
    this.transporter = nodemailer.createTransport({
      host: options.host,
      port: options.port,
      secure: options.secure ?? false,
      auth: {
        user: options.auth.user,
        pass: options.auth.pass,
      },
      pool: options.pool ?? true,
      maxConnections: options.maxConnections ?? 5,
    } as any);
  }

  private formatAddress(addr: NormalizedEmailAddress): string {
    return addr.name ? `"${addr.name}" <${addr.email}>` : addr.email;
  }

  public async send(message: NormalizedEmailMessage): Promise<SendEmailResult> {
    try {
      const mailOptions = {
        from: this.formatAddress(message.from),
        to: message.to.map((a) => this.formatAddress(a)).join(', '),
        cc: message.cc ? message.cc.map((a) => this.formatAddress(a)).join(', ') : undefined,
        bcc: message.bcc ? message.bcc.map((a) => this.formatAddress(a)).join(', ') : undefined,
        replyTo: message.replyTo ? this.formatAddress(message.replyTo) : undefined,
        subject: message.subject,
        text: message.text,
        html: message.html,
        headers: message.headers,
        attachments: message.attachments?.map((att) => ({
          filename: att.filename,
          content: att.content,
          path: att.path,
          contentType: att.contentType,
          cid: att.cid,
          encoding: att.encoding,
        })),
      };

      const info = await this.transporter.sendMail(mailOptions);

      return {
        success: true,
        messageId: info.messageId || `smtp-${Date.now()}`,
        provider: this.name,
        timestamp: new Date(),
        recipientCount: message.to.length + (message.cc?.length || 0) + (message.bcc?.length || 0),
        rawResponse: info,
      };
    } catch (error: any) {
      // SMTP 4xx codes indicate transient errors (try again later)
      // 5xx codes indicate permanent errors (user unknown, mailbox not found, etc.)
      const responseCode = error.responseCode ? Number(error.responseCode) : undefined;
      const isTransient =
        (responseCode && responseCode >= 400 && responseCode < 500) ||
        error.code === 'ETIMEDOUT' ||
        error.code === 'ECONNRESET' ||
        error.code === 'ECONNREFUSED' ||
        error.code === 'ENOTFOUND' ||
        error.code === 'EAI_AGAIN';

      throw new EmailProviderError({
        message: `SMTP dispatch failed: ${error.message || String(error)}`,
        provider: this.name,
        isTransient: Boolean(isTransient),
        statusCode: responseCode,
        originalError: error,
      });
    }
  }

  public async verifyConnection(): Promise<boolean> {
    try {
      await this.transporter.verify();
      return true;
    } catch (error: any) {
      throw new EmailProviderError({
        message: `SMTP connection verification failed: ${error.message || String(error)}`,
        provider: this.name,
        isTransient: true,
        originalError: error,
      });
    }
  }
}
