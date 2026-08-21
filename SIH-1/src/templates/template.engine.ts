import fs from 'fs';
import path from 'path';
import { ITemplateEngine } from '../core/interfaces.js';

export class TemplateEngine implements ITemplateEngine {
  private inMemoryTemplates: Map<string, string> = new Map();
  private templateDirectory: string;

  constructor(templateDirectory?: string) {
    this.templateDirectory = templateDirectory || path.join(process.cwd(), 'src', 'templates', 'views');
  }

  /**
   * Registers a template string in-memory under a specific name.
   */
  public registerTemplate(name: string, content: string): void {
    this.inMemoryTemplates.set(name, content);
  }

  /**
   * Escapes HTML entities to prevent Cross-Site Scripting (XSS) in email bodies.
   */
  private escapeHtml(str: string): string {
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  /**
   * Resolves a nested property path from a context object (e.g., 'user.profile.name').
   */
  private resolveValue(pathStr: string, context: Record<string, unknown>): unknown {
    const parts = pathStr.trim().split('.');
    let current: any = context;
    for (const part of parts) {
      if (current === undefined || current === null) return undefined;
      current = current[part];
    }
    return current;
  }

  /**
   * Renders raw template content with the given data context.
   */
  public renderString(templateContent: string, data: Record<string, unknown>): string {
    let output = templateContent;

    // 1. Process Iterations: {{#each list}}...{{/each}}
    const eachRegex = /\{\{#each\s+([a-zA-Z0-9_.]+)\}\}([\s\S]*?)\{\{\/each\}\}/g;
    output = output.replace(eachRegex, (_, listKey, blockContent) => {
      const list = this.resolveValue(listKey, data);
      if (!Array.isArray(list)) return '';

      return list
        .map((item, index) => {
          let itemBlock = blockContent;
          // Support {{this}} for primitive items
          itemBlock = itemBlock.replace(/\{\{\s*this\s*\}\}/g, String(item ?? ''));
          itemBlock = itemBlock.replace(/\{\{\s*@index\s*\}\}/g, String(index));

          if (typeof item === 'object' && item !== null) {
            // Replace item fields
            itemBlock = this.renderString(itemBlock, { ...data, ...item });
          }
          return itemBlock;
        })
        .join('');
    });

    // 2. Process Positive Conditionals: {{#if condition}}...{{/if}}
    const ifRegex = /\{\{#if\s+([a-zA-Z0-9_.]+)\}\}([\s\S]*?)\{\{\/if\}\}/g;
    output = output.replace(ifRegex, (_, conditionKey, blockContent) => {
      const value = this.resolveValue(conditionKey, data);
      const isTruthy = Boolean(value) && (!Array.isArray(value) || value.length > 0);
      return isTruthy ? this.renderString(blockContent, data) : '';
    });

    // 3. Process Negative Conditionals: {{#unless condition}}...{{/unless}}
    const unlessRegex = /\{\{#unless\s+([a-zA-Z0-9_.]+)\}\}([\s\S]*?)\{\{\/unless\}\}/g;
    output = output.replace(unlessRegex, (_, conditionKey, blockContent) => {
      const value = this.resolveValue(conditionKey, data);
      const isFalsy = !value || (Array.isArray(value) && value.length === 0);
      return isFalsy ? this.renderString(blockContent, data) : '';
    });

    // 4. Process Raw HTML Interpolation: {{{rawHtml}}}
    const rawVarRegex = /\{\{\{\s*([a-zA-Z0-9_.]+)\s*\}\}\}/g;
    output = output.replace(rawVarRegex, (_, key) => {
      const val = this.resolveValue(key, data);
      return val !== undefined && val !== null ? String(val) : '';
    });

    // 5. Process Escaped Variable Interpolation: {{var}}
    const varRegex = /\{\{\s*([a-zA-Z0-9_.]+)\s*\}\}/g;
    output = output.replace(varRegex, (_, key) => {
      const val = this.resolveValue(key, data);
      return val !== undefined && val !== null ? this.escapeHtml(String(val)) : '';
    });

    return output;
  }

  /**
   * Loads template content from memory or file system.
   */
  private loadTemplateContent(templateName: string): string {
    // Check in-memory store first
    if (this.inMemoryTemplates.has(templateName)) {
      return this.inMemoryTemplates.get(templateName)!;
    }

    // Try finding on disk (.html or .hbs)
    const possibleExtensions = ['', '.html', '.hbs'];
    for (const ext of possibleExtensions) {
      const candidatePath = path.isAbsolute(templateName)
        ? templateName + ext
        : path.join(this.templateDirectory, templateName + ext);

      if (fs.existsSync(candidatePath) && fs.statSync(candidatePath).isFile()) {
        return fs.readFileSync(candidatePath, 'utf-8');
      }
    }

    throw new Error(`[TemplateError] Could not find template "${templateName}" in "${this.templateDirectory}" or in-memory store.`);
  }

  /**
   * Renders a named template with optional layout wrapper.
   */
  public async render(
    templateName: string,
    data: Record<string, unknown>,
    layoutName?: string
  ): Promise<string> {
    const rawContent = this.loadTemplateContent(templateName);
    const bodyRendered = this.renderString(rawContent, data);

    if (layoutName) {
      const rawLayout = this.loadTemplateContent(layoutName);
      return this.renderString(rawLayout, {
        ...data,
        body: bodyRendered,
        content: bodyRendered,
      });
    }

    return bodyRendered;
  }
}
