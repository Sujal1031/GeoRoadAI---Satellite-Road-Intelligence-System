import { AppConfig } from '../config/env.js';
import { IEmailProvider } from '../core/interfaces.js';
import { MockEmailProvider } from './mock.provider.js';
import { SmtpEmailProvider } from './smtp.provider.js';
import { ResendEmailProvider } from './resend.provider.js';
import { SendGridEmailProvider } from './sendgrid.provider.js';

export class EmailProviderFactory {
  /**
   * Instantiates the appropriate email provider adapter based on config.
   */
  public static create(config: AppConfig): IEmailProvider {
    switch (config.EMAIL_PROVIDER) {
      case 'smtp':
        return new SmtpEmailProvider({
          host: config.SMTP_HOST!,
          port: config.SMTP_PORT!,
          secure: config.SMTP_SECURE,
          auth: {
            user: config.SMTP_USER!,
            pass: config.SMTP_PASS!,
          },
          pool: config.SMTP_POOL,
          maxConnections: config.SMTP_MAX_CONNECTIONS,
        });

      case 'resend':
        return new ResendEmailProvider({
          apiKey: config.RESEND_API_KEY!,
        });

      case 'sendgrid':
        return new SendGridEmailProvider({
          apiKey: config.SENDGRID_API_KEY!,
        });

      case 'mock':
      default:
        return new MockEmailProvider();
    }
  }
}
