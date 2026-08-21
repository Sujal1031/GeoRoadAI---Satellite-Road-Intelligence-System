import { ILogger } from '../core/interfaces.js';

export type LogLevel = 'debug' | 'info' | 'warn' | 'error';

const LOG_LEVEL_PRIORITIES: Record<LogLevel, number> = {
  debug: 10,
  info: 20,
  warn: 30,
  error: 40,
};

export class ConsoleLogger implements ILogger {
  private minLevelPriority: number;

  constructor(private level: LogLevel = 'info') {
    this.minLevelPriority = LOG_LEVEL_PRIORITIES[level] || 20;
  }

  private shouldLog(level: LogLevel): boolean {
    return LOG_LEVEL_PRIORITIES[level] >= this.minLevelPriority;
  }

  private formatEntry(level: LogLevel, message: string, meta?: Record<string, unknown>, error?: unknown): string {
    const entry: Record<string, unknown> = {
      timestamp: new Date().toISOString(),
      level: level.toUpperCase(),
      message,
      ...(meta && Object.keys(meta).length > 0 ? { meta } : {}),
      ...(error ? { error: error instanceof Error ? { message: error.message, stack: error.stack, name: error.name } : error } : {}),
    };

    return JSON.stringify(entry);
  }

  debug(message: string, meta?: Record<string, unknown>): void {
    if (this.shouldLog('debug')) {
      console.debug(this.formatEntry('debug', message, meta));
    }
  }

  info(message: string, meta?: Record<string, unknown>): void {
    if (this.shouldLog('info')) {
      console.info(this.formatEntry('info', message, meta));
    }
  }

  warn(message: string, meta?: Record<string, unknown>): void {
    if (this.shouldLog('warn')) {
      console.warn(this.formatEntry('warn', message, meta));
    }
  }

  error(message: string, error?: unknown, meta?: Record<string, unknown>): void {
    if (this.shouldLog('error')) {
      console.error(this.formatEntry('error', message, meta, error));
    }
  }
}

/**
 * Default singleton logger instance.
 */
export const defaultLogger = new ConsoleLogger(
  (process.env.LOG_LEVEL as LogLevel) || 'info'
);
