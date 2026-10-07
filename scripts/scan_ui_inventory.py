#!/usr/bin/env python3
"""
UI Text Scanner for Multi-Agent CRM (EN -> VI Localization)
Extracts UI text strings from templates, admin, forms, models, and static JS/CSS.
Outputs:
- docs/i18n/ui_text_inventory.md
- docs/i18n/file_categories.md
"""

import os
import re
import glob
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path("/home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm")
DOCS_I18N = BASE_DIR / "docs" / "i18n"
DOCS_I18N.mkdir(parents=True, exist_ok=True)

# Regex patterns for HTML templates
RE_TRANS = re.compile(r'{%\s*(?:trans|translate)\s+["\'](.*?)["\']', re.IGNORECASE)
RE_BLOCKTRANS = re.compile(r'{%\s*(?:blocktrans|blocktranslate)[^%]*%}(.*?){%\s*(?:endblocktrans|endblocktranslate)\s*%}', re.DOTALL | re.IGNORECASE)
RE_HTML_TAGS = re.compile(r'<([a-zA-Z0-9]+)[^>]*>(.*?)</\1>', re.DOTALL)
RE_BUTTON = re.compile(r'<button[^>]*>(.*?)</button>', re.DOTALL | re.IGNORECASE)
RE_HEADING = re.compile(r'<h[1-6][^>]*>(.*?)</h[1-6]>', re.DOTALL | re.IGNORECASE)
RE_LABEL = re.compile(r'<label[^>]*>(.*?)</label>', re.DOTALL | re.IGNORECASE)
RE_PLACEHOLDER = re.compile(r'placeholder=["\'](.*?)["\']', re.IGNORECASE)
RE_TITLE_ATTR = re.compile(r'title=["\'](.*?)["\']', re.IGNORECASE)
RE_ARIA_LABEL = re.compile(r'aria-label=["\'](.*?)["\']', re.IGNORECASE)

# Regex patterns for Python
RE_GETTEXT = re.compile(r'_\(["\'](.*?)["\']\)')
RE_VERBOSE_NAME = re.compile(r'verbose_name\s*=\s*(?:_\()?["\'](.*?)["\']\)?')
RE_VERBOSE_NAME_PLURAL = re.compile(r'verbose_name_plural\s*=\s*(?:_\()?["\'](.*?)["\']\)?')
RE_HELP_TEXT = re.compile(r'help_text\s*=\s*(?:_\()?["\'](.*?)["\']\)?')
RE_ERROR_MESSAGES = re.compile(r'error_messages\s*=\s*\{.*?["\'](?:invalid|required)["\']\s*:\s*(?:_\()?["\'](.*?)["\']\)?', re.DOTALL)

# Regex patterns for JS
RE_JS_ALERT = re.compile(r'alert\(["\'](.*?)["\']\)')
RE_JS_CONFIRM = re.compile(r'confirm\(["\'](.*?)["\']\)')
RE_JS_PROMPT = re.compile(r'prompt\(["\'](.*?)["\']\)')

def is_code_or_var(text):
    text = text.strip()
    if not text:
        return True
    if text.startswith('{%') and text.endswith('%}'):
        return True
    if text.startswith('{{') and text.endswith('}}'):
        return True
    if re.match(r'^[a-zA-Z0-9_.\-]+$', text) and (' ' not in text and len(text) < 15):
        # Likely variable, CSS class, or symbol unless it's a known short word
        common_words = {'save', 'edit', 'delete', 'cancel', 'submit', 'approve', 'reject', 'view', 'add', 'back', 'close', 'search', 'filter', 'reset', 'all', 'new', 'next', 'previous'}
        if text.lower() not in common_words:
            return True
    return False

def clean_html_text(text):
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'\{%.*?%\}', ' ', text)
    text = re.sub(r'\{\{.*?\}\}', ' ', text)
    text = ' '.join(text.split())
    return text.strip()

inventory = defaultdict(list)
file_categories = defaultdict(list)
stats = {
    'total_files': 0,
    'total_strings': 0,
    'by_category': defaultdict(int),
    'by_type': defaultdict(int)
}

def scan_template_file(filepath):
    rel_path = filepath.relative_to(BASE_DIR).as_posix()
    strings_found = []
    
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()
        
    for line_no, line in enumerate(lines, 1):
        # Trans tags
        for m in RE_TRANS.finditer(line):
            val = m.group(1).strip()
            if val and not is_code_or_var(val):
                strings_found.append((line_no, 'trans_tag', val))
                
        # Aria-labels
        for m in RE_ARIA_LABEL.finditer(line):
            val = m.group(1).strip()
            if val and not is_code_or_var(val):
                strings_found.append((line_no, 'aria_label', val))

        # Placeholders
        for m in RE_PLACEHOLDER.finditer(line):
            val = m.group(1).strip()
            if val and not is_code_or_var(val):
                strings_found.append((line_no, 'placeholder', val))

        # Titles
        for m in RE_TITLE_ATTR.finditer(line):
            val = m.group(1).strip()
            if val and not is_code_or_var(val):
                strings_found.append((line_no, 'title_attr', val))

        # Buttons
        for m in RE_BUTTON.finditer(line):
            val = clean_html_text(m.group(1))
            if val and not is_code_or_var(val):
                strings_found.append((line_no, 'button_text', val))

        # Headings
        for m in RE_HEADING.finditer(line):
            val = clean_html_text(m.group(1))
            if val and not is_code_or_var(val):
                strings_found.append((line_no, 'heading', val))

        # Labels
        for m in RE_LABEL.finditer(line):
            val = clean_html_text(m.group(1))
            if val and not is_code_or_var(val):
                strings_found.append((line_no, 'label', val))

    return rel_path, strings_found

def scan_python_file(filepath):
    rel_path = filepath.relative_to(BASE_DIR).as_posix()
    strings_found = []
    
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()

    for line_no, line in enumerate(lines, 1):
        for m in RE_GETTEXT.finditer(line):
            val = m.group(1).strip()
            if val:
                strings_found.append((line_no, 'gettext', val))

        for m in RE_VERBOSE_NAME.finditer(line):
            val = m.group(1).strip()
            if val:
                strings_found.append((line_no, 'verbose_name', val))

        for m in RE_VERBOSE_NAME_PLURAL.finditer(line):
            val = m.group(1).strip()
            if val:
                strings_found.append((line_no, 'verbose_name_plural', val))

        for m in RE_HELP_TEXT.finditer(line):
            val = m.group(1).strip()
            if val:
                strings_found.append((line_no, 'help_text', val))

    return rel_path, strings_found

def scan_js_file(filepath):
    rel_path = filepath.relative_to(BASE_DIR).as_posix()
    strings_found = []
    
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()

    for line_no, line in enumerate(lines, 1):
        for m in RE_JS_ALERT.finditer(line):
            strings_found.append((line_no, 'js_alert', m.group(1)))
        for m in RE_JS_CONFIRM.finditer(line):
            strings_found.append((line_no, 'js_confirm', m.group(1)))
        for m in RE_JS_PROMPT.finditer(line):
            strings_found.append((line_no, 'js_prompt', m.group(1)))

    return rel_path, strings_found

# Categorize files
def determine_category(rel_path):
    if 'templates/admin/agent_runtime/actionproposal' in rel_path:
        return 'Governance Cockpit (ActionProposal)'
    elif 'templates/admin/knowledge' in rel_path:
        return 'Knowledge Cockpit (GraphRAG)'
    elif 'templates/agent_runtime/workspace' in rel_path:
        return 'Workspace (Sales & Operator BFF)'
    elif 'deal_cockpit.html' in rel_path or 'crm/deal/' in rel_path:
        return 'Deal Cockpit & CRM Deals'
    elif 'copilot' in rel_path:
        return 'AI Copilot Drawer & Guidance'
    elif 'dashboards' in rel_path:
        return 'CRM Dashboards'
    elif 'templates/admin/' in rel_path:
        return 'Django Admin Templates'
    elif rel_path.startswith('templates/'):
        return 'Root Base & Shared Templates'
    elif 'templates' in rel_path:
        app_name = rel_path.split('/')[0]
        return f'{app_name.capitalize()} App Templates'
    elif 'admin.py' in rel_path or '/site/' in rel_path:
        return 'Django ModelAdmin & Site Config'
    elif 'models' in rel_path:
        return 'Django Models (verbose_name & help_text)'
    elif 'forms' in rel_path:
        return 'Django Forms (labels & error_messages)'
    elif rel_path.endswith('.js'):
        return 'Frontend JavaScript'
    elif rel_path.endswith('.css'):
        return 'Frontend CSS'
    return 'Other UI Files'

# Run scan
print("Scanning HTML templates...")
for html_file in BASE_DIR.glob("**/*.html"):
    if ".venv" in html_file.parts or ".git" in html_file.parts:
        continue
    rel_path, strings = scan_template_file(html_file)
    cat = determine_category(rel_path)
    file_categories[cat].append(rel_path)
    if strings:
        inventory[rel_path].extend(strings)
        stats['by_category'][cat] += len(strings)
        for _, stype, _ in strings:
            stats['by_type'][stype] += 1
        stats['total_strings'] += len(strings)

print("Scanning Python Admin, Models, Forms...")
py_patterns = [
    "*/admin.py", "*/**/admin.py",
    "*/models.py", "*/**/models.py", "*/**/models/*.py",
    "*/forms.py", "*/**/forms.py", "*/**/forms/*.py",
    "*/site/*.py"
]
scanned_py = set()
for pattern in py_patterns:
    for py_file in BASE_DIR.glob(pattern):
        if ".venv" in py_file.parts or ".git" in py_file.parts or "tests" in py_file.parts:
            continue
        if py_file in scanned_py:
            continue
        scanned_py.add(py_file)
        rel_path, strings = scan_python_file(py_file)
        cat = determine_category(rel_path)
        file_categories[cat].append(rel_path)
        if strings:
            inventory[rel_path].extend(strings)
            stats['by_category'][cat] += len(strings)
            for _, stype, _ in strings:
                stats['by_type'][stype] += 1
            stats['total_strings'] += len(strings)

print("Scanning JavaScript...")
for js_file in BASE_DIR.glob("**/*.js"):
    if ".venv" in js_file.parts or ".git" in js_file.parts or "vendor" in js_file.parts or "admin/js" in js_file.parts or "docs/site" in js_file.parts:
        continue
    rel_path, strings = scan_js_file(js_file)
    cat = determine_category(rel_path)
    file_categories[cat].append(rel_path)
    if strings:
        inventory[rel_path].extend(strings)
        stats['by_category'][cat] += len(strings)
        for _, stype, _ in strings:
            stats['by_type'][stype] += 1
        stats['total_strings'] += len(strings)

stats['total_files'] = len(inventory)
print(f"Total files with UI text: {stats['total_files']}")
print(f"Total UI strings detected: {stats['total_strings']}")

# Generate docs/i18n/file_categories.md
with open(DOCS_I18N / "file_categories.md", "w", encoding="utf-8") as f:
    f.write("# Phân Loại Tệp Tin Giao Diện Người Dùng (UI File Categorization)\n\n")
    f.write(f"Tổng số phân hệ danh mục: {len(file_categories)}\n")
    f.write(f"Tổng số tệp tin đã rà soát: {sum(len(v) for v in file_categories.values())}\n\n")
    f.write("| Danh mục (Category) | Số lượng tệp (File Count) | Số chuỗi UI (String Count) |\n")
    f.write("|---------------------|---------------------------|----------------------------|\n")
    for cat, files in sorted(file_categories.items()):
        cnt = stats['by_category'].get(cat, 0)
        f.write(f"| {cat} | {len(set(files))} | {cnt} |\n")
    f.write("\n---\n\n")
    for cat, files in sorted(file_categories.items()):
        f.write(f"## {cat}\n\n")
        for fp in sorted(set(files)):
            str_cnt = len(inventory.get(fp, []))
            f.write(f"- `{fp}` ({str_cnt} UI strings)\n")
        f.write("\n")

# Generate docs/i18n/ui_text_inventory.md
with open(DOCS_I18N / "ui_text_inventory.md", "w", encoding="utf-8") as f:
    f.write("# Bảng Kê Chi Tiết Văn Bản Giao Diện (UI Text Inventory EN → VI)\n\n")
    f.write(f"- **Tổng số tệp chứa UI text**: {stats['total_files']}\n")
    f.write(f"- **Tổng số chuỗi UI trích xuất**: {stats['total_strings']}\n\n")
    f.write("## Thống Kê Theo Loại Phần Tử (By Element Type)\n\n")
    f.write("| Loại phần tử | Số lượng |\n")
    f.write("|--------------|----------|\n")
    for stype, count in sorted(stats['by_type'].items(), key=lambda x: -x[1]):
        f.write(f"| `{stype}` | {count} |\n")
    f.write("\n---\n\n")
    f.write("## Danh Mục Chi Tiết Từng Tệp\n\n")
    for fp, items in sorted(inventory.items()):
        cat = determine_category(fp)
        f.write(f"### `{fp}`\n")
        f.write(f"*Phân loại: {cat}* — **{len(items)} chuỗi**\n\n")
        f.write("| Dòng | Loại | Văn bản gốc (English / Context) |\n")
        f.write("|------|------|---------------------------------|\n")
        # deduplicate by line and text
        seen = set()
        for line_no, stype, text in items:
            key = (line_no, text)
            if key in seen:
                continue
            seen.add(key)
            cleaned = text.replace('|', '\\|').replace('\n', ' ')
            if len(cleaned) > 120:
                cleaned = cleaned[:117] + '...'
            f.write(f"| {line_no} | `{stype}` | {cleaned} |\n")
        f.write("\n")

print("Generated docs/i18n/ui_text_inventory.md and docs/i18n/file_categories.md successfully.")
