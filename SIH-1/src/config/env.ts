import { z } from 'zod';
import dotenv from 'dotenv';

// Load environment variables from .env if present
dotenv.config();

/**
 * Base configuration schema for application runtime and defaults.
 */
const BaseConfigSchema = z.object({
  NODE_ENV: z.enum(['development', 'test', 'production']).default('development'),
  EMAIL_PROVIDER: z.enum(['smtp', 'resend', 'sendgrid', 'mock']).default('mock'),
  
  // Default sender settings
  EMAIL_FROM_ADDRESS: z.string().email({ message: 'Invalid EMAIL_FROM_ADDRESS' }).default('noreply@example.com'),
  EMAIL_FROM_NAME: z.string().default('Modular Email Service'),
  EMAIL_REPLY_TO: z.string().email().optional(),

  // Resilience & retry settings
  EMAIL_MAX_RETRIES: z.coerce.number().int().min(0).max(10).default(3),
  EMAIL_RETRY_BASE_DELAY_MS: z.coerce.number().int().min(100).default(1000),
  EMAIL_RETRY_MAX_DELAY_MS: z.coerce.number().int().min(500).default(10000),

  // Logging settings
  LOG_LEVEL: z.enum(['debug', 'info', 'warn', 'error']).default('info'),

  // SMTP Settings
  SMTP_HOST: z.string().optional(),
  SMTP_PORT: z.coerce.number().int().positive().optional(),
  SMTP_SECURE: z.preprocess((val) => val === 'true' || val === true, z.boolean()).default(false),
  SMTP_USER: z.string().optional(),
  SMTP_PASS: z.string().optional(),
  SMTP_POOL: z.preprocess((val) => val === 'true' || val === true, z.boolean()).default(true),
  SMTP_MAX_CONNECTIONS: z.coerce.number().int().positive().default(5),

  // API Key Settings
  RESEND_API_KEY: z.string().optional(),
  SENDGRID_API_KEY: z.string().optional(),
});

/**
 * Super-refinement schema verifying that provider-specific credentials exist for the chosen provider.
 */
export const ConfigSchema = BaseConfigSchema.superRefine((data, ctx) => {
  if (data.EMAIL_PROVIDER === 'smtp') {
    if (!data.SMTP_HOST) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['SMTP_HOST'],
        message: 'SMTP_HOST is required when EMAIL_PROVIDER is "smtp"',
      });
    }
    if (!data.SMTP_PORT) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['SMTP_PORT'],
        message: 'SMTP_PORT is required when EMAIL_PROVIDER is "smtp"',
      });
    }
    if (!data.SMTP_USER) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['SMTP_USER'],
        message: 'SMTP_USER is required when EMAIL_PROVIDER is "smtp"',
      });
    }
    if (!data.SMTP_PASS) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['SMTP_PASS'],
        message: 'SMTP_PASS is required when EMAIL_PROVIDER is "smtp"',
      });
    }
  } else if (data.EMAIL_PROVIDER === 'resend') {
    if (!data.RESEND_API_KEY) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['RESEND_API_KEY'],
        message: 'RESEND_API_KEY is required when EMAIL_PROVIDER is "resend"',
      });
    }
  } else if (data.EMAIL_PROVIDER === 'sendgrid') {
    if (!data.SENDGRID_API_KEY) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['SENDGRID_API_KEY'],
        message: 'SENDGRID_API_KEY is required when EMAIL_PROVIDER is "sendgrid"',
      });
    }
  }
});

export type AppConfig = z.infer<typeof ConfigSchema>;

let cachedConfig: AppConfig | null = null;

/**
 * Validates and returns the loaded configuration.
 * Throws a detailed error on startup if environment variables fail validation.
 */
export function loadConfig(overrideEnv?: Record<string, unknown>): AppConfig {
  const envToValidate = overrideEnv ?? process.env;
  const result = ConfigSchema.safeParse(envToValidate);

  if (!result.success) {
    const errorDetails = result.error.errors
      .map((err) => `  - [${err.path.join('.')}]: ${err.message}`)
      .join('\n');
    throw new Error(
      `[EmailConfigError] Invalid email service configuration:\n${errorDetails}`
    );
  }

  cachedConfig = result.data;
  return cachedConfig;
}

/**
 * Retrieves the active validated configuration singleton.
 */
export function getConfig(): AppConfig {
  if (!cachedConfig) {
    return loadConfig();
  }
  return cachedConfig;
}
