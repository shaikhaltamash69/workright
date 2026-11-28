"""
Validation tests for knowledge/rules.yaml structure and citations.

Ensures every rule has proper source citations and the cited articles exist in source documents.
"""
import pytest
import yaml
import re
from pathlib import Path


# Load rules.yaml once for all tests
RULES_FILE = Path(__file__).parent.parent / "knowledge" / "rules.yaml"
SOURCES_DIR = Path(__file__).parent.parent / "knowledge" / "sources" / "text"

with open(RULES_FILE, 'r', encoding='utf-8') as f:
    RULES = yaml.safe_load(f)


class NoDuplicatesLoader(yaml.SafeLoader):
    """Custom YAML loader that raises error on duplicate keys."""
    pass


def construct_mapping_no_duplicates(loader, node):
    """Check for duplicate keys in mapping."""
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=False)
        if key in mapping:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"found duplicate key: {key}",
                key_node.start_mark
            )
        value = loader.construct_object(value_node, deep=True)
        mapping[key] = value
    return mapping


NoDuplicatesLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    construct_mapping_no_duplicates
)


def find_all_rules(data, path=""):
    """
    Recursively find all rule entries in the YAML that have 'status' field.
    Returns list of (path, rule_dict) tuples.
    """
    rules = []
    
    if isinstance(data, dict):
        # If this dict has a 'status' field, it's a rule
        if 'status' in data:
            rules.append((path, data))
        
        # Recurse into nested dicts
        for key, value in data.items():
            new_path = f"{path}.{key}" if path else key
            rules.extend(find_all_rules(value, new_path))
    
    elif isinstance(data, list):
        # Recurse into lists
        for idx, item in enumerate(data):
            new_path = f"{path}[{idx}]"
            rules.extend(find_all_rules(item, new_path))
    
    return rules


def load_source_text(source_file):
    """Load the extracted text from a source file."""
    if not source_file:
        return None
    
    source_path = SOURCES_DIR / source_file.replace('.pdf', '.txt')
    
    if not source_path.exists():
        return None
    
    with open(source_path, 'r', encoding='utf-8') as f:
        return f.read()


class TestRulesYAMLStructure:
    """Test the structure and completeness of rules.yaml"""
    
    def test_rules_yaml_loads(self):
        """Ensure rules.yaml is valid YAML."""
        assert RULES is not None
        assert isinstance(RULES, dict)
    
    def test_no_duplicate_keys(self):
        """Ensure rules.yaml has no duplicate keys at any level."""
        with open(RULES_FILE, 'r', encoding='utf-8') as f:
            # This will raise ConstructorError if duplicates exist
            yaml.load(f, Loader=NoDuplicatesLoader)
    
    def test_has_version(self):
        """Ensure rules.yaml has version field."""
        assert 'version' in RULES
        assert RULES['version'] is not None
    
    def test_has_verification_status(self):
        """Ensure rules.yaml has verification_status field."""
        assert 'verification_status' in RULES
        assert RULES['verification_status'] in ['VERIFIED', 'UNVERIFIED_BY_HUMAN', 'PARTIAL']
    
    def test_has_primary_sources(self):
        """Ensure rules.yaml lists primary sources."""
        assert 'primary_sources' in RULES
        assert isinstance(RULES['primary_sources'], list)
        assert len(RULES['primary_sources']) > 0


class TestRuleEntries:
    """Test individual rule entries."""
    
    @pytest.fixture
    def all_rules(self):
        """Get all rules with status field."""
        return find_all_rules(RULES)
    
    def test_all_rules_have_status(self, all_rules):
        """Every rule entry must have a 'status' field."""
        # This is guaranteed by find_all_rules, but test for clarity
        for path, rule in all_rules:
            assert 'status' in rule, f"Rule at {path} missing 'status' field"
    
    def test_status_values_are_valid(self, all_rules):
        """Status must be one of: verified, interpretation, or null."""
        allowed_statuses = ['verified', 'interpretation', None]
        
        invalid_rules = []
        for path, rule in all_rules:
            status = rule.get('status')
            if status not in allowed_statuses:
                invalid_rules.append((path, status))
        
        if invalid_rules:
            msg = "Invalid status values found:\n"
            for path, status in invalid_rules:
                msg += f"  {path}: status={repr(status)}\n"
            msg += f"\nAllowed values: {allowed_statuses}"
            pytest.fail(msg)
    
    def test_verified_rules_have_source_file(self, all_rules):
        """Rules with status='verified' or 'interpretation' must have source_file."""
        missing = []
        
        for path, rule in all_rules:
            if rule.get('status') in ['verified', 'interpretation']:
                if 'source_file' not in rule or rule['source_file'] is None:
                    missing.append(path)
        
        if missing:
            msg = "Verified/interpretation rules missing source_file:\n"
            for path in missing:
                msg += f"  {path}\n"
            pytest.fail(msg)
    
    def test_verified_rules_have_article(self, all_rules):
        """Rules with status='verified' or 'interpretation' must have article number."""
        missing = []
        
        for path, rule in all_rules:
            if rule.get('status') in ['verified', 'interpretation']:
                if 'article' not in rule or rule['article'] is None:
                    missing.append(path)
        
        if missing:
            msg = "Verified/interpretation rules missing article:\n"
            for path in missing:
                msg += f"  {path}\n"
            pytest.fail(msg)
    
    def test_source_files_exist(self, all_rules):
        """Source files referenced in rules must exist as extracted text."""
        missing_files = set()
        
        for path, rule in all_rules:
            source_file = rule.get('source_file')
            if source_file:
                text_file = SOURCES_DIR / source_file.replace('.pdf', '.txt')
                if not text_file.exists():
                    missing_files.add((source_file, str(text_file)))
        
        if missing_files:
            msg = "Source text files not found:\n"
            for pdf, txt in missing_files:
                msg += f"  {pdf} -> {txt}\n"
            pytest.fail(msg)
    
    def test_cited_articles_exist_in_source(self, all_rules):
        r"""
        Verify that cited article numbers appear in the source text.
        Uses regex ^\s*Article\s*\(\s*N\s*\) anchored to line start to avoid cross-references.
        """
        missing_articles = []
        
        for path, rule in all_rules:
            status = rule.get('status')
            if status not in ['verified', 'interpretation']:
                continue
            
            source_file = rule.get('source_file')
            article = rule.get('article')
            
            if not source_file or not article:
                continue
            
            # Load source text
            source_text = load_source_text(source_file)
            if source_text is None:
                # Already caught by test_source_files_exist
                continue
            
            # Build regex pattern anchored to line start
            article_str = str(article)
            
            # Special case for "Annex"
            if article_str.lower() == "annex":
                # Check for "Annex No." or "ANNEX" at line start
                pattern = re.compile(r'^\s*(Annex|ANNEX)', re.MULTILINE)
                found = pattern.search(source_text) is not None
            else:
                # Use whitespace-tolerant regex: ^\s*Article\s*\(\s*N\s*\)
                pattern = re.compile(
                    r'^\s*Article\s*\(\s*' + re.escape(article_str) + r'\s*\)',
                    re.MULTILINE
                )
                found = pattern.search(source_text) is not None
            
            if not found:
                missing_articles.append((path, source_file, article))
        
        if missing_articles:
            msg = "Articles not found in source documents:\n"
            for path, source, article in missing_articles:
                msg += f"  {path}\n"
                msg += f"    source: {source}, article: {article}\n"
            msg += "\nNote: This could mean:\n"
            msg += "  - Wrong article number\n"
            msg += "  - Wrong source file\n"
            msg += "  - Article exists but formatting differs\n"
            pytest.fail(msg)


class TestNoInventedRules:
    """Ensure no rules are invented without source backing."""
    
    def test_no_todo_placeholders(self):
        """Check for TODO markers that indicate incomplete extraction."""
        def find_todos(data, path=""):
            todos = []
            if isinstance(data, dict):
                for key, value in data.items():
                    new_path = f"{path}.{key}" if path else key
                    if isinstance(value, str) and "TODO" in value:
                        todos.append((new_path, value))
                    todos.extend(find_todos(value, new_path))
            elif isinstance(data, list):
                for idx, item in enumerate(data):
                    new_path = f"{path}[{idx}]"
                    todos.extend(find_todos(item, new_path))
            return todos
        
        todos = find_todos(RULES)
        
        if todos:
            msg = "TODO placeholders found (need extraction):\n"
            for path, value in todos:
                msg += f"  {path}: {value[:100]}\n"
            pytest.fail(msg)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
