import { IEmailProvider } from '../core/interfaces.js';
import { NormalizedEmailMessage, SendEmailResult, EmailProviderError } from '../core/types.js';

export class MockEmailProvider implements IEmailProvider {
  public readonly name = 'mock';
  public sentMessages: NormalizedEmailMessage[] = [];
  private simulateFailureCount = 0;
  private simulateFailureError: Error | null = null;

  /**
   * Resets internal message store and simulation flags.
   */
  public clear(): void {
    this.sentMessages = [];
    this.simulateFailureCount = 0;
    this.simulateFailureError = null;
  }

  /**
   * Simulates transient or permanent failures for testing retry policies.
   */
  public simulateFailures(count: number, error?: Error): void {
    this.simulateFailureCount = count;
    this.simulateFailureError = error || new EmailProviderError({
      message: 'Simulated temporary network outage (503 Service Unavailable)',
      provider: this.name,
      isTransient: true,
      statusCode: 503,
    });
  }

  public async send(message: NormalizedEmailMessage): Promise<SendEmailResult> {
    if (this.simulateFailureCount > 0) {
      this.simulateFailureCount--;
      throw (
        this.simulateFailureError ||
        new EmailProviderError({
          message: 'Simulated network connection drop',
          provider: this.name,
          isTransient: true,
        })
      );
    }

    this.sentMessages.push(message);

    return {
      success: true,
      messageId: `mock-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`,
      provider: this.name,
      timestamp: new Date(),
      recipientCount: message.to.length + (message.cc?.length || 0) + (message.bcc?.length || 0),
      rawResponse: { recorded: true },
    };
  }

  public async verifyConnection(): Promise<boolean> {
    return true;
  }
}
