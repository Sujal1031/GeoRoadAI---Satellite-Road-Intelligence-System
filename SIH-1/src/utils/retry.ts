import { EmailProviderError } from '../core/types.js';
import { ILogger } from '../core/interfaces.js';

export interface RetryOptions {
  maxRetries: number;
  baseDelayMs: number;
  maxDelayMs: number;
  logger?: ILogger;
  shouldRetry?: (error: unknown, attempt: number) => boolean;
}

/**
 * Checks whether an error is transient (temporary network issue, rate limiting, or server error).
 */
export function isTransientError(error: unknown): boolean {
  if (error instanceof EmailProviderError) {
    return error.isTransient;
  }

  if (error instanceof Error) {
    const msg = error.message.toLowerCase();
    const code = (error as { code?: string }).code;

    // Check system network codes
    if (code && ['ECONNRESET', 'ETIMEDOUT', 'ECONNREFUSED', 'EHOSTUNREACH', 'ENOTFOUND', 'EPIPE'].includes(code)) {
      return true;
    }

    // Check HTTP status patterns
    if (msg.includes('429') || msg.includes('too many requests')) return true;
    if (msg.includes('500') || msg.includes('internal server error')) return true;
    if (msg.includes('502') || msg.includes('bad gateway')) return true;
    if (msg.includes('503') || msg.includes('service unavailable')) return true;
    if (msg.includes('504') || msg.includes('gateway timeout')) return true;
    if (msg.includes('timeout') || msg.includes('network error')) return true;
  }

  return false;
}

/**
 * Calculates exponential backoff with full jitter.
 */
export function calculateBackoff(attempt: number, baseDelayMs: number, maxDelayMs: number): number {
  const calculatedDelay = baseDelayMs * Math.pow(2, attempt);
  const cappedDelay = Math.min(calculatedDelay, maxDelayMs);
  // Full jitter: uniformly distributed random delay between 0 and cappedDelay
  return Math.floor(Math.random() * cappedDelay);
}

/**
 * Sleeps for a specified number of milliseconds.
 */
export const sleep = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms));

/**
 * Executes an asynchronous operation with exponential backoff and jitter retries.
 */
export async function withRetry<T>(
  operation: () => Promise<T>,
  options: RetryOptions
): Promise<T> {
  const {
    maxRetries,
    baseDelayMs,
    maxDelayMs,
    logger,
    shouldRetry = isTransientError,
  } = options;

  let lastError: unknown;

  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    try {
      return await operation();
    } catch (error) {
      lastError = error;

      if (attempt >= maxRetries || !shouldRetry(error, attempt)) {
        if (logger) {
          logger.warn(`Retry aborted after ${attempt} attempt(s).`, {
            attempt,
            maxRetries,
            willRetry: false,
            error: error instanceof Error ? error.message : String(error),
          });
        }
        throw error;
      }

      const delay = calculateBackoff(attempt, baseDelayMs, maxDelayMs);

      if (logger) {
        logger.warn(`Transient error encountered. Retrying in ${delay}ms... (Attempt ${attempt + 1} of ${maxRetries})`, {
          attempt: attempt + 1,
          maxRetries,
          delayMs: delay,
          error: error instanceof Error ? error.message : String(error),
        });
      }

      await sleep(delay);
    }
  }

  throw lastError;
}
