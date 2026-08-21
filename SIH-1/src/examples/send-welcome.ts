import { EmailService } from '../services/email.service.js';
import { MockEmailProvider } from '../providers/mock.provider.js';
import { ConsoleLogger } from '../utils/logger.js';

async function main() {
  console.log('🚀 --- Example 1: Sending Welcome Email with Dynamic Template ---');

  const logger = new ConsoleLogger('debug');
  const mockProvider = new MockEmailProvider();

  // Initialize service with MockProvider for demonstration
  const emailService = new EmailService({
    provider: mockProvider,
    logger,
  });

  const result = await emailService.send({
    to: {
      name: 'Alice Johnson',
      email: 'alice.johnson@example.com',
    },
    subject: 'Welcome to our Platform!',
    template: {
      name: 'welcome',
      layout: 'layout',
      data: {
        name: 'Alice',
        appName: 'Our Platform',
        companyName: 'Our Organization',
        activationUrl: 'https://app.example.com/activate?token=abc123xyz789',
        supportEmail: 'support@example.com',
        currentYear: new Date().getFullYear(),
        features: [
          'High-throughput transactional email delivery',
          'Intelligent provider failover & retry mechanism',
          'Dynamic HTML template compilation with layouts',
          'Rich attachments & inline media embedding',
        ],
      },
    },
  });

  console.log('\n✅ Dispatch Result:', result);
  console.log('\n📩 Sent Message Preview:');
  console.log('To:', mockProvider.sentMessages[0].to);
  console.log('Subject:', mockProvider.sentMessages[0].subject);
  console.log('HTML snippet:\n', mockProvider.sentMessages[0].html.substring(0, 300) + '...');
}

main().catch((err) => {
  console.error('❌ Example failed:', err);
});
