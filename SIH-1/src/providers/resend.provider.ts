import fs from 'fs';
import { IEmailProvider } from '../core/interfaces.js';
import {
  NormalizedEmailMessage,
  SendEmailResult,
  EmailProviderError,
  NormalizedEmailAddress,
} from '../core/types.js';

export interface ResendProviderOptions {
  apiKey: string;
  baseUrl?: string;
}

export class ResendEmailProvider implements IEmailProvider {
  public readonly name = 'resend';
  private apiKey: string;
  private baseUrl: string;

  constructor(options: ResendProviderOptions) {
    this.apiKey = options.apiKey;
    this.baseUrl = options.baseUrl || 'https://api.resend.com';
  }

  private formatAddress(addr: NormalizedEmailAddress): string {
    return addr.name ? `${addr.name} <${addr.email}>` : addr.email;
  }

  public async send(message: NormalizedEmailMessage): Promise<SendEmailResult> {
    try {
      // Prepare attachments
      const attachments = message.attachments?.map((att) => {
        let contentBuffer: Buffer;
        if (att.content) {
          contentBuffer = Buffer.isBuffer(att.content) ? att.content : Buffer.from(att.content);
        } else if (att.path) {
          contentBuffer = fs.readFileSync(att.path);
        } else {
          contentBuffer = Buffer.from('');
        }

        return {
          filename: att.filename,
          content: contentBuffer.toString('base64'),
        };
      });

      const payload = {
        from: this.formatAddress(message.from),
        to: message.to.map((a) => a.email),
        cc: message.cc ? message.cc.map((a) => a.email) : undefined,
        bcc: message.bcc ? message.bcc.map((a) => a.email) : undefined,
        reply_to: message.replyTo ? this.formatAddress(message.replyTo) : undefined,
        subject: message.subject,
        html: message.html,
        text: message.text,
        headers: message.headers,
        tags: message.tags ? Object.entries(message.tags).map(([name, value]) => ({ name, value })) : undefined,
        attachments,
      };

      const response = await fetch(`${this.baseUrl}/emails`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${this.apiKey}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      });

      const data = (await response.json()) as any;

      if (!response.ok) {
        const isTransient = response.status === 429 || (response.status >= 500 && response.status < 600);
        throw new EmailProviderError({
          message: `Resend API error (${response.status}): ${data.message || JSON.stringify(data)}`,
          provider: this.name,
          isTransient,
          statusCode: response.status,
          originalError: data,
        });
      }

      return {
        success: true,
        messageId: data.id || `resend-${Date.now()}`,
        provider: this.name,
        timestamp: new Date(),
        recipientCount: message.to.length + (message.cc?.length || 0) + (message.bcc?.length || 0),
        rawResponse: data,
      };
    } catch (error: any) {
      if (error instanceof EmailProviderError) throw error;

      throw new EmailProviderError({
        message: `Resend dispatch failed: ${error.message || String(error)}`,
        provider: this.name,
        isTransient: true,
        originalError: error,
      });
    }
  }

  public async verifyConnection(): Promise<boolean> {
    try {
      const response = await fetch(`${this.baseUrl}/api-keys`, {
        method: 'GET',
        headers: {
          Authorization: `Bearer ${this.apiKey}`,
        },
      });
      return response.ok;
    } catch {
      return false;
    }
  }
}
