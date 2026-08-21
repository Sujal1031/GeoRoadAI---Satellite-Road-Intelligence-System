import { describe, it, expect, vi } from 'vitest';
import { withRetry, calculateBackoff, isTransientError } from '../src/utils/retry.js';
import { EmailProviderError } from '../src/core/types.js';

describe('Retry Utility', () => {
  it('calculates backoff within maximum jitter boundary', () => {
    const delay = calculateBackoff(2, 100, 1000);
    // 100 * 2^2 = 400. Full jitter means delay is in range [0, 400]
    expect(delay).toBeGreaterThanOrEqual(0);
    expect(delay).toBeLessThanOrEqual(400);
  });

  it('caps delay at maxDelayMs', () => {
    const delay = calculateBackoff(10, 1000, 5000);
    expect(delay).toBeLessThanOrEqual(5000);
  });

  it('identifies transient errors correctly', () => {
    const transientError = new EmailProviderError({
      message: 'Rate limit exceeded',
      provider: 'test',
      isTransient: true,
    });
    const permanentError = new EmailProviderError({
      message: 'Invalid API key',
      provider: 'test',
      isTransient: false,
    });
    const networkError = new Error('getaddrinfo ENOTFOUND api.resend.com');
    (networkError as any).code = 'ENOTFOUND';

    expect(isTransientError(transientError)).toBe(true);
    expect(isTransientError(permanentError)).toBe(false);
    expect(isTransientError(networkError)).toBe(true);
  });

  it('succeeds immediately when operation succeeds on first attempt', async () => {
    const op = vi.fn().mockResolvedValue('success');
    const result = await withRetry(op, {
      maxRetries: 3,
      baseDelayMs: 10,
      maxDelayMs: 50,
    });

    expect(result).toBe('success');
    expect(op).toHaveBeenCalledTimes(1);
  });

  it('retries transient failures and returns result when eventual attempt succeeds', async () => {
    let calls = 0;
    const op = vi.fn().mockImplementation(async () => {
      calls++;
      if (calls < 3) {
        throw new EmailProviderError({
          message: 'Temporary 503 error',
          provider: 'test',
          isTransient: true,
        });
      }
      return 'recovered';
    });

    const result = await withRetry(op, {
      maxRetries: 3,
      baseDelayMs: 5,
      maxDelayMs: 20,
    });

    expect(result).toBe('recovered');
    expect(calls).toBe(3);
  });

  it('aborts immediately and does not retry for permanent non-transient errors', async () => {
    const permanentErr = new EmailProviderError({
      message: 'Unauthorized (401)',
      provider: 'test',
      isTransient: false,
    });

    const op = vi.fn().mockRejectedValue(permanentErr);

    await expect(
      withRetry(op, {
        maxRetries: 3,
        baseDelayMs: 5,
        maxDelayMs: 20,
      })
    ).rejects.toThrow('Unauthorized (401)');

    expect(op).toHaveBeenCalledTimes(1);
  });
});
