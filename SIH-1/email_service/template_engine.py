"""
Lightweight and safe HTML template engine for Python Email Service.
Supports nested variables, iterations, conditionals, and layout wrappers.
"""

import html
import os
import re
from typing import Any, Dict, List, Optional


class TemplateEngine:
    def __init__(self, template_dir: Optional[str] = None):
        self.template_dir = template_dir or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates"
        )
        self.in_memory_templates: Dict[str, str] = {}

    def register_template(self, name: str, content: str) -> None:
        """Stores a template string in-memory."""
        self.in_memory_templates[name] = content

    def _resolve_value(self, path: str, context: Dict[str, Any]) -> Any:
        """Resolves dotted property paths like 'user.profile.name'."""
        parts = path.strip().split(".")
        curr = context
        for part in parts:
            if curr is None:
                return None
            if isinstance(curr, dict):
                curr = curr.get(part)
            elif hasattr(curr, part):
                curr = getattr(curr, part)
            else:
                return None
        return curr

    def render_string(self, template_str: str, data: Dict[str, Any]) -> str:
        """Renders dynamic placeholders, iterations, conditionals, and variable substitutions."""
        output = template_str

        # 1. Process Iterations: {{#each list}}...{{/each}}
        each_pattern = re.compile(r"\{\{#each\s+([a-zA-Z0-9_.]+)\}\}([\s\S]*?)\{\{/each\}\}")
        
        def replace_each(match: re.Match) -> str:
            list_key = match.group(1)
            block_content = match.group(2)
            items = self._resolve_value(list_key, data)
            if not isinstance(items, (list, tuple)):
                return ""

            rendered_blocks = []
            for index, item in enumerate(items):
                item_block = block_content
                item_block = item_block.replace("{{this}}", str(item if item is not None else ""))
                item_block = item_block.replace("{{@index}}", str(index))

                if isinstance(item, dict):
                    merged_ctx = {**data, **item}
                    item_block = self.render_string(item_block, merged_ctx)
                rendered_blocks.append(item_block)

            return "".join(rendered_blocks)

        output = each_pattern.sub(replace_each, output)

        # 2. Process Conditionals: {{#if condition}}...{{/if}}
        if_pattern = re.compile(r"\{\{#if\s+([a-zA-Z0-9_.]+)\}\}([\s\S]*?)\{\{/if\}\}")

        def replace_if(match: re.Match) -> str:
            cond_key = match.group(1)
            block = match.group(2)
            val = self._resolve_value(cond_key, data)
            is_truthy = bool(val) and (not isinstance(val, (list, dict)) or len(val) > 0)
            return self.render_string(block, data) if is_truthy else ""

        output = if_pattern.sub(replace_if, output)

        # 3. Process Negative Conditionals: {{#unless condition}}...{{/unless}}
        unless_pattern = re.compile(r"\{\{#unless\s+([a-zA-Z0-9_.]+)\}\}([\s\S]*?)\{\{/unless\}\}")

        def replace_unless(match: re.Match) -> str:
            cond_key = match.group(1)
            block = match.group(2)
            val = self._resolve_value(cond_key, data)
            is_falsy = not val or (isinstance(val, (list, dict)) and len(val) == 0)
            return self.render_string(block, data) if is_falsy else ""

        output = unless_pattern.sub(replace_unless, output)

        # 4. Raw HTML Interpolation: {{{rawHtml}}}
        raw_pattern = re.compile(r"\{\{\{\s*([a-zA-Z0-9_.]+)\s*\}\}\}")

        def replace_raw(match: re.Match) -> str:
            key = match.group(1)
            val = self._resolve_value(key, data)
            return str(val) if val is not None else ""

        output = raw_pattern.sub(replace_raw, output)

        # 5. Escaped Variable Interpolation: {{var}}
        var_pattern = re.compile(r"\{\{\s*([a-zA-Z0-9_.]+)\s*\}\}")

        def replace_var(match: re.Match) -> str:
            key = match.group(1)
            val = self._resolve_value(key, data)
            return html.escape(str(val)) if val is not None else ""

        output = var_pattern.sub(replace_var, output)

        return output

    def load_template_content(self, template_name: str) -> str:
        """Loads template text from memory or disk."""
        if template_name in self.in_memory_templates:
            return self.in_memory_templates[template_name]

        extensions = ["", ".html", ".jinja", ".hbs"]
        for ext in extensions:
            candidate = (
                template_name + ext
                if os.path.isabs(template_name)
                else os.path.join(self.template_dir, template_name + ext)
            )
            if os.path.exists(candidate) and os.path.isfile(candidate):
                with open(candidate, "r", encoding="utf-8") as f:
                    return f.read()

        raise FileNotFoundError(
            f"[TemplateError] Could not find template '{template_name}' in '{self.template_dir}' or in-memory store."
        )

    def render(self, template_name: str, data: Dict[str, Any], layout_name: Optional[str] = None) -> str:
        """Renders named template with an optional outer layout."""
        body_content = self.load_template_content(template_name)
        body_rendered = self.render_string(body_content, data)

        if layout_name:
            layout_content = self.load_template_content(layout_name)
            merged_context = {**data, "body": body_rendered, "content": body_rendered}
            return self.render_string(layout_content, merged_context)

        return body_rendered
