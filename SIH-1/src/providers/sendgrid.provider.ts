import fs from 'fs';
import { IEmailProvider } from '../core/interfaces.js';
import {
  NormalizedEmailMessage,
  SendEmailResult,
  EmailProviderError,
  NormalizedEmailAddress,
} from '../core/types.js';

export interface SendGridProviderOptions {
  apiKey: string;
  baseUrl?: string;
}

export class SendGridEmailProvider implements IEmailProvider {
  public readonly name = 'sendgrid';
  private apiKey: string;
  private baseUrl: string;

  constructor(options: SendGridProviderOptions) {
    this.apiKey = options.apiKey;
    this.baseUrl = options.baseUrl || 'https://api.sendgrid.com/v3';
  }

  private mapAddress(addr: NormalizedEmailAddress): { email: string; name?: string } {
    return {
      email: addr.email,
      name: addr.name || undefined,
    };
  }

  public async send(message: NormalizedEmailMessage): Promise<SendEmailResult> {
    try {
      // Build content array
      const content: Array<{ type: string; value: string }> = [];
      if (message.text) {
        content.push({ type: 'text/plain', value: message.text });
      }
      if (message.html) {
        content.push({ type: 'text/html', value: message.html });
      }

      // Build attachments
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
          content: contentBuffer.toString('base64'),
          filename: att.filename,
          type: att.contentType || 'application/octet-stream',
          disposition: att.cid ? 'inline' : 'attachment',
          content_id: att.cid,
        };
      });

      const payload = {
        personalizations: [
          {
            to: message.to.map((a) => this.mapAddress(a)),
            cc: message.cc?.map((a) => this.mapAddress(a)),
            bcc: message.bcc?.map((a) => this.mapAddress(a)),
            subject: message.subject,
          },
        ],
        from: this.mapAddress(message.from),
        reply_to: message.replyTo ? this.mapAddress(message.replyTo) : undefined,
        content,
        headers: message.headers,
        custom_args: message.tags,
        attachments: attachments && attachments.length > 0 ? attachments : undefined,
      };

      const response = await fetch(`${this.baseUrl}/mail/send`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${this.apiKey}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        let errorDetails = '';
        try {
          const body = await response.json();
          errorDetails = JSON.stringify(body);
        } catch {
          errorDetails = await response.text();
        }

        const isTransient = response.status === 429 || (response.status >= 500 && response.status < 600);
        throw new EmailProviderError({
          message: `SendGrid API error (${response.status}): ${errorDetails}`,
          provider: this.name,
          isTransient,
          statusCode: response.status,
          originalError: errorDetails,
        });
      }

      // SendGrid returns 202 Accepted and header X-Message-Id
      const messageId = response.headers.get('X-Message-Id') || `sg-${Date.now()}`;

      return {
        success: true,
        messageId,
        provider: this.name,
        timestamp: new Date(),
        recipientCount: message.to.length + (message.cc?.length || 0) + (message.bcc?.length || 0),
        rawResponse: { status: response.status },
      };
    } catch (error: any) {
      if (error instanceof EmailProviderError) throw error;

      throw new EmailProviderError({
        message: `SendGrid dispatch failed: ${error.message || String(error)}`,
        provider: this.name,
        isTransient: true,
        originalError: error,
      });
    }
  }

  public async verifyConnection(): Promise<boolean> {
    try {
      const response = await fetch(`${this.baseUrl}/user/profile`, {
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
