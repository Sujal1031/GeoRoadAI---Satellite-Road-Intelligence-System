import { describe, it, expect } from 'vitest';
import { TemplateEngine } from '../src/templates/template.engine.js';

describe('TemplateEngine', () => {
  const engine = new TemplateEngine();

  it('interpolates variables with HTML escaping', () => {
    const template = '<p>Hello {{name}}, welcome to {{app}}!</p>';
    const result = engine.renderString(template, {
      name: 'John <Doe> & Jane',
      app: 'MyApp',
    });

    expect(result).toBe('<p>Hello John &lt;Doe&gt; &amp; Jane, welcome to MyApp!</p>');
  });

  it('supports raw HTML interpolation without escaping using triple curly braces', () => {
    const template = '<div>{{{rawContent}}}</div>';
    const result = engine.renderString(template, {
      rawContent: '<span>Safe <b>HTML</b></span>',
    });

    expect(result).toBe('<div><span>Safe <b>HTML</b></span></div>');
  });

  it('handles nested property paths', () => {
    const template = 'User: {{user.profile.firstName}} {{user.profile.lastName}}';
    const result = engine.renderString(template, {
      user: {
        profile: {
          firstName: 'Sarah',
          lastName: 'Connor',
        },
      },
    });

    expect(result).toBe('User: Sarah Connor');
  });

  it('renders conditional #if blocks', () => {
    const template = '{{#if isPremium}}⭐ Premium Member{{/if}}{{#if isTrial}}⌛ Free Trial{{/if}}';
    const result = engine.renderString(template, {
      isPremium: true,
      isTrial: false,
    });

    expect(result).toBe('⭐ Premium Member');
  });

  it('renders conditional #unless blocks', () => {
    const template = '{{#unless isSubscribed}}Please subscribe!{{/unless}}';
    const result = engine.renderString(template, {
      isSubscribed: false,
    });

    expect(result).toBe('Please subscribe!');
  });

  it('renders #each iteration blocks for arrays and objects', () => {
    const template = '<ul>{{#each items}}<li>{{@index}}: {{name}} - ${{price}}</li>{{/each}}</ul>';
    const result = engine.renderString(template, {
      items: [
        { name: 'Coffee', price: 4 },
        { name: 'Tea', price: 3 },
      ],
    });

    expect(result).toBe('<ul><li>0: Coffee - $4</li><li>1: Tea - $3</li></ul>');
  });

  it('renders #each iteration blocks for primitive arrays using {{this}}', () => {
    const template = 'Tags: {{#each tags}}#{{this}} {{/each}}';
    const result = engine.renderString(template, {
      tags: ['tech', 'cloud', 'email'],
    });

    expect(result).toBe('Tags: #tech #cloud #email ');
  });

  it('renders layout wrapping properly', async () => {
    engine.registerTemplate('testLayout', '<html><body>{{{body}}} - Footer</body></html>');
    engine.registerTemplate('testView', '<h1>Welcome {{name}}</h1>');

    const result = await engine.render('testView', { name: 'Alice' }, 'testLayout');
    expect(result).toBe('<html><body><h1>Welcome Alice</h1> - Footer</body></html>');
  });
});
