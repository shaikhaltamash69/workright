"""
Generate citation report for all rules in rules.yaml.
Shows: rule_path | source_file | article | heading_title | rule_description
"""
import yaml
from pathlib import Path

# Load rules.yaml
rules_file = Path('knowledge/rules.yaml')
with open(rules_file, 'r', encoding='utf-8') as f:
    rules = yaml.safe_load(f)

# Source text directory
sources_dir = Path('knowledge/sources/text')

def find_article_title(source_file, article_num):
    """Find the title that appears right after Article (N) in the source text."""
    if not source_file:
        return "N/A"
    
    text_file = sources_dir / source_file.replace('.pdf', '.txt')
    if not text_file.exists():
        return f"[FILE NOT FOUND: {text_file}]"
    
    with open(text_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    article_str = str(article_num)
    # Look for lines starting with "Article (N)" or "Article (N )" with optional spaces
    # The law PDF prints "Article (3 )" with space before closing paren
    import re
    pattern = re.compile(r'^\s*Article\s*\(\s*' + re.escape(article_str) + r'\s*\)', re.IGNORECASE)
    
    for i, line in enumerate(lines):
        if pattern.match(line) or (article_str.lower() == "annex" and "Annex No." in line):
            # Title is typically the next non-empty line
            for j in range(i+1, min(i+5, len(lines))):
                next_line = lines[j].strip()
                if next_line and not next_line.startswith('===') and not next_line.startswith('PAGE'):
                    return next_line
            return "[NO TITLE FOUND]"
    
    return f"[ARTICLE {article_num} NOT FOUND]"

def find_all_rules(data, path=""):
    """Recursively find all rules with source_file+article."""
    rules_list = []
    
    if isinstance(data, dict):
        source_file = data.get('source_file')
        article = data.get('article')
        description = data.get('description', data.get('note', ''))
        
        if source_file and article:
            rules_list.append({
                'path': path,
                'source_file': source_file,
                'article': article,
                'description': str(description)[:80]  # Truncate long descriptions
            })
        
        # Recurse
        for key, value in data.items():
            new_path = f"{path}.{key}" if path else key
            rules_list.extend(find_all_rules(value, new_path))
    
    elif isinstance(data, list):
        for idx, item in enumerate(data):
            new_path = f"{path}[{idx}]"
            rules_list.extend(find_all_rules(item, new_path))
    
    return rules_list

# Find all rules
all_rules = find_all_rules(rules)

# Generate report
report_lines = [
    "# Citation Report for rules.yaml",
    "",
    "Generated to verify that article citations match the actual article titles in source documents.",
    "",
    "| Rule Path | Source File | Article | Heading Title | Description |",
    "|-----------|-------------|---------|---------------|-------------|"
]

for rule in sorted(all_rules, key=lambda x: x['path']):
    title = find_article_title(rule['source_file'], rule['article'])
    source_short = rule['source_file'].replace('-2021.pdf', '').replace('-2022.pdf', '').replace('-2026.pdf', '')
    
    report_lines.append(
        f"| {rule['path']} | {source_short} | {rule['article']} | {title} | {rule['description']} |"
    )

report_lines.append("")
report_lines.append("## How to Use This Report")
report_lines.append("")
report_lines.append("1. **Check for mismatches**: If the heading title doesn't match the rule's purpose, the citation is wrong.")
report_lines.append("2. **Example of WRONG citation**: `probation | exec-regs | 9 | Activity of Recruitment Agencies` - Article 9 in Exec Regs is about recruitment agencies, not probation.")
report_lines.append("3. **Example of CORRECT citation**: `probation | labour-law | 9 | Probationary Period` - This matches!")
report_lines.append("")

# Write report
report_file = Path('knowledge/citation_report.md')
with open(report_file, 'w', encoding='utf-8') as f:
    f.write('\n'.join(report_lines))

print(f"✅ Citation report written to {report_file}")
print(f"📊 Found {len(all_rules)} rules with citations")
