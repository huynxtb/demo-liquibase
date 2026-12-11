#!/usr/bin/env python3
"""Check object changelog naming, SQL references, IDs, and JDBC SQL hygiene."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("procedures", "functions", "views")
errors = []
ids = {}
sql_file_pattern = re.compile(r"^\s*path:\s*[\"']?([^\"'\s]+\.sql)[\"']?\s*$", re.M)
id_pattern = re.compile(r"^\s*id:\s*[\"']?([^\"'\s]+)[\"']?\s*$", re.M)

for kind in KINDS:
    changelog_dir = ROOT / "database-object-changelogs" / kind
    object_dir = ROOT / "database-objects" / kind
    for path in changelog_dir.glob("*"):
        if path.is_file() and path.suffix.lower() not in (".yaml", ".yml"):
            errors.append(f"Unexpected file in {path.relative_to(ROOT)}; includeAll directories must contain YAML changelogs only")

    for changelog in sorted(changelog_dir.glob("*.y*ml")):
        expected = f"{changelog.stem}.sql"
        canonical = object_dir / expected
        if not canonical.is_file():
            errors.append(f"{changelog.relative_to(ROOT)} has no canonical SQL file {canonical.relative_to(ROOT)}")
        content = changelog.read_text(encoding="utf-8")
        found_ids = id_pattern.findall(content)
        if len(found_ids) != 1:
            errors.append(f"{changelog.relative_to(ROOT)} must contain exactly one stable changeset id")
        for change_id in found_ids:
            if change_id in ids:
                errors.append(f"Duplicate changeset id {change_id!r}: {ids[change_id]} and {changelog.relative_to(ROOT)}")
            ids[change_id] = str(changelog.relative_to(ROOT))
        if not re.search(r"^\s*runOnChange:\s*true\s*$", content, re.M):
            errors.append(f"{changelog.relative_to(ROOT)} must set runOnChange: true")
        refs = sql_file_pattern.findall(content)
        if len(refs) != 1:
            errors.append(f"{changelog.relative_to(ROOT)} must reference exactly one canonical SQL file")
        elif Path(refs[0]).name != expected:
            errors.append(f"{changelog.relative_to(ROOT)} must reference {expected}, found {refs[0]}")
        if canonical.is_file():
            sql = canonical.read_text(encoding="utf-8")
            if re.search(r"^\s*GO\s*;?\s*$", sql, re.I | re.M):
                errors.append(f"{canonical.relative_to(ROOT)} contains GO, which is a SQLCMD batch separator, not JDBC SQL")

if errors:
    print("Database object validation failed:", file=sys.stderr)
    for error in errors:
        print(f"- {error}", file=sys.stderr)
    sys.exit(1)

print("Database object conventions are valid.")
