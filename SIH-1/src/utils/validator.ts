import { z } from 'zod';
import {
  EmailAddress,
  EmailAttachment,
  EmailMessage,
  EmailRecipientsInput,
  NormalizedEmailAddress,
  NormalizedEmailMessage,
} from '../core/types.js';

// Standard RFC 5322 compliant regex for practical email validation
export const EMAIL_REGEX = /^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$/;

/**
 * Zod schema for a single email address item.
 */
export const EmailAddressSchema = z.union([
  z.string().trim().regex(EMAIL_REGEX, { message: 'Invalid email address format' }),
  z.object({
    name: z.string().trim().min(1).optional(),
    email: z.string().trim().regex(EMAIL_REGEX, { message: 'Invalid email address format' }),
  }),
]);

/**
 * Zod schema for single or array of email recipients.
 */
export const EmailRecipientsSchema = z.union([
  EmailAddressSchema,
  z.array(EmailAddressSchema).min(1, { message: 'Recipient array cannot be empty' }),
]);

/**
 * Zod schema for an email attachment.
 */
export const EmailAttachmentSchema = z.object({
  filename: z.string().trim().min(1, { message: 'Attachment filename cannot be empty' }),
  content: z.union([z.instanceof(Buffer), z.string()]).optional(),
  path: z.string().trim().min(1).optional(),
  contentType: z.string().trim().optional(),
  cid: z.string().trim().optional(),
  encoding: z.string().trim().optional(),
}).refine((att) => att.content !== undefined || att.path !== undefined, {
  message: 'Attachment must provide either "content" (Buffer/string) or "path" (file path)',
});

/**
 * Zod schema validating incoming EmailMessage.
 */
export const EmailMessageSchema = z.object({
  to: EmailRecipientsSchema,
  from: EmailAddressSchema.optional(),
  cc: EmailRecipientsSchema.optional(),
  bcc: EmailRecipientsSchema.optional(),
  replyTo: EmailAddressSchema.optional(),
  subject: z.string().trim().min(1, { message: 'Email subject cannot be empty' }),
  text: z.string().optional(),
  html: z.string().optional(),
  template: z.object({
    name: z.string().trim().min(1, { message: 'Template name is required' }),
    data: z.record(z.unknown()),
    layout: z.string().optional(),
  }).optional(),
  attachments: z.array(EmailAttachmentSchema).optional(),
  headers: z.record(z.string()).optional(),
  tags: z.record(z.string()).optional(),
}).refine(
  (msg) => Boolean(msg.text || msg.html || msg.template),
  { message: 'Email must include at least one of: text body, html body, or template configuration' }
);

/**
 * Normalizes an EmailAddress input into a NormalizedEmailAddress object.
 */
export function normalizeEmailAddress(address: EmailAddress): NormalizedEmailAddress {
  if (typeof address === 'string') {
    return { email: address.trim() };
  }
  return {
    email: address.email.trim(),
    name: address.name?.trim(),
  };
}

/**
 * Normalizes single or multiple recipient inputs into an array of NormalizedEmailAddress objects.
 */
export function normalizeRecipients(input?: EmailRecipientsInput): NormalizedEmailAddress[] | undefined {
  if (!input) return undefined;
  if (Array.isArray(input)) {
    return input.map(normalizeEmailAddress);
  }
  return [normalizeEmailAddress(input)];
}

/**
 * Validates raw EmailMessage inputs against the schema and throws a structured error if invalid.
 */
export function validateEmailMessage(message: EmailMessage): EmailMessage {
  const result = EmailMessageSchema.safeParse(message);
  if (!result.success) {
    const issues = result.error.errors.map((e) => `  - [${e.path.join('.')}]: ${e.message}`).join('\n');
    throw new Error(`[EmailValidationError] Invalid email message payload:\n${issues}`);
  }
  return result.data as EmailMessage;
}
