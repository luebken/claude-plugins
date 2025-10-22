#!/usr/bin/env python3
"""
Markdown File Validator

Validates markdown files with YAML frontmatter against JSON Schema definitions.
Used for validating CRM entity files (contacts, companies, opportunities, activities).

Usage:
    python validate-md.py <directory>

Example:
    python validate-md.py crm/contacts
"""

import sys
import os
import re
from pathlib import Path
import yaml
from jsonschema import validate, Draft202012Validator
from jsonschema.exceptions import ValidationError


def extract_frontmatter(file_path):
    """
    Extract YAML frontmatter from a markdown file.

    Args:
        file_path: Path to the markdown file

    Returns:
        dict: Parsed YAML frontmatter

    Raises:
        ValueError: If frontmatter is missing or malformed
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Match YAML frontmatter between --- delimiters
    pattern = r'^---\s*\n(.*?)\n---\s*\n'
    match = re.match(pattern, content, re.DOTALL)

    if not match:
        raise ValueError("No YAML frontmatter found (must be enclosed in --- delimiters)")

    frontmatter_text = match.group(1)

    try:
        return yaml.safe_load(frontmatter_text)
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML syntax: {e}")


def validate_directory(directory_path):
    """
    Validate all markdown files in a directory against its schema.yaml.

    Args:
        directory_path: Path to directory containing schema.yaml and .md files

    Returns:
        tuple: (total_files, valid_files, error_count)
    """
    directory = Path(directory_path)

    if not directory.exists():
        print(f"❌ Error: Directory '{directory_path}' does not exist")
        return (0, 0, 1)

    if not directory.is_dir():
        print(f"❌ Error: '{directory_path}' is not a directory")
        return (0, 0, 1)

    # Load schema
    schema_path = directory / "schema.yaml"
    if not schema_path.exists():
        print(f"❌ Error: schema.yaml not found in '{directory_path}'")
        return (0, 0, 1)

    try:
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema = yaml.safe_load(f)
    except yaml.YAMLError as e:
        print(f"❌ Error loading schema.yaml: {e}")
        return (0, 0, 1)

    # Validate schema itself
    try:
        Draft202012Validator.check_schema(schema)
    except Exception as e:
        print(f"❌ Schema validation error: {e}")
        return (0, 0, 1)

    # Find all markdown files (excluding schema.yaml)
    md_files = sorted(directory.glob("*.md"))

    if not md_files:
        print(f"⚠️  Warning: No .md files found in '{directory_path}'")
        return (0, 0, 0)

    # Validate each file
    total_files = len(md_files)
    valid_files = 0
    error_count = 0

    for md_file in md_files:
        try:
            # Extract and validate frontmatter
            frontmatter = extract_frontmatter(md_file)
            validate(instance=frontmatter, schema=schema)

            # Success
            print(f"✓ OK: {md_file.name} is valid")
            valid_files += 1

        except ValueError as e:
            # Frontmatter extraction error
            print(f"❌ {md_file.name} parsing error: {e}")
            try:
                rel_path = md_file.relative_to(Path.cwd())
            except ValueError:
                rel_path = md_file
            print(f"   In file: {rel_path}")
            print()
            error_count += 1

        except ValidationError as e:
            # Schema validation error
            print(f"❌ {md_file.name} validation error: {e.message}")
            if e.path:
                path_str = " -> ".join(map(str, e.path))
                print(f"   At path: {path_str}")
            try:
                rel_path = md_file.relative_to(Path.cwd())
            except ValueError:
                rel_path = md_file
            print(f"   In file: {rel_path}")
            print()
            error_count += 1

    return (total_files, valid_files, error_count)


def main():
    """Main entry point for the validation script."""
    if len(sys.argv) != 2:
        print("Usage: python validate-md.py <directory>")
        print()
        print("Example:")
        print("  python validate-md.py crm/contacts")
        print()
        print("Validates all .md files in the directory against the schema.yaml")
        sys.exit(1)

    directory_path = sys.argv[1]

    print(f"Validating markdown files in: {directory_path}")
    print("=" * 60)
    print()

    total, valid, errors = validate_directory(directory_path)

    # Print summary
    print()
    print("=" * 60)
    if errors == 0 and total > 0:
        print(f"✓ SUCCESS: All {total} files are valid! 👍")
    elif errors > 0:
        print(f"❌ FAILED: {errors} error(s) found in {total} file(s)")
        print(f"   Valid: {valid}/{total}")
        sys.exit(1)
    else:
        print("No files to validate")


if __name__ == "__main__":
    main()
