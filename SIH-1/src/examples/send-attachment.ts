import { EmailService } from '../services/email.service.js';
import { MockEmailProvider } from '../providers/mock.provider.js';
import { ConsoleLogger } from '../utils/logger.js';

async function main() {
  console.log('🚀 --- Example 2: Sending Email with Buffer and File Attachments ---');

  const logger = new ConsoleLogger('info');
  const mockProvider = new MockEmailProvider();

  const emailService = new EmailService({
    provider: mockProvider,
    logger,
  });

  // Create sample in-memory buffer attachment (e.g. CSV report)
  const csvData = 'InvoiceID,Date,Item,Amount\nINV-2026-001,2026-08-17,Cloud Compute Unit,49.00\nINV-2026-001,2026-08-17,Pro Storage Tier,19.00\n';
  const csvBuffer = Buffer.from(csvData, 'utf-8');

  // Create sample mock PDF buffer
  const pdfBuffer = Buffer.from('%PDF-1.4 Mock invoice PDF document buffer contents...', 'utf-8');

  const result = await emailService.send({
    to: [
      { name: 'Finance Department', email: 'billing@clientcorp.com' },
      'accountspayable@clientcorp.com',
    ],
    cc: 'cfo@clientcorp.com',
    subject: 'Receipt for Invoice #INV-2026-001',
    template: {
      name: 'invoice',
      layout: 'layout',
      data: {
        customerName: 'Client Corp Inc.',
        companyName: 'Our Organization',
        invoiceNumber: 'INV-2026-001',
        date: 'August 17, 2026',
        currentYear: new Date().getFullYear(),
        items: [
          { description: 'Cloud Compute Instance (4 vCPU, 16GB RAM)', quantity: 1, amount: '49.00' },
          { description: 'Pro NVMe Storage Add-on (500GB)', quantity: 1, amount: '19.00' },
        ],
        totalAmount: '68.00',
      },
    },
    attachments: [
      {
        filename: 'invoice-INV-2026-001.pdf',
        content: pdfBuffer,
        contentType: 'application/pdf',
      },
      {
        filename: 'billing-breakdown.csv',
        content: csvBuffer,
        contentType: 'text/csv',
      },
    ],
  });

  console.log('\n✅ Dispatch Result:', result);
  console.log('\n📎 Recorded Attachments:');
  mockProvider.sentMessages[0].attachments?.forEach((att) => {
    console.log(` - ${att.filename} (${att.contentType || 'unknown'}, Buffer size: ${Buffer.isBuffer(att.content) ? att.content.length : 'N/A'} bytes)`);
  });
}

main().catch((err) => {
  console.error('❌ Example failed:', err);
});
