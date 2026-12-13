"""Look up a word or one of its recorded components in an Etymix JSON dataset.

Only recorded words and components are matched. No fuzzy search, inferred
components, or additional interpretations are generated.
"""

import argparse
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit


DEFAULT_DATA = Path(__file__).with_name("sample.json")


def _nonempty_string(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a nonempty string")


def _http_url(value, field):
    """Check basic URL syntax only; never contact the URL."""
    _nonempty_string(value, field)
    try:
        parsed = urlsplit(value)
        valid = (
            parsed.scheme.lower() in {"http", "https"}
            and bool(parsed.hostname)
            and not any(character.isspace() or ord(character) < 32 for character in value)
        )
        # Accessing port also rejects malformed or out-of-range port numbers.
        parsed.port
    except ValueError:
        valid = False
    if not valid:
        raise ValueError(f"{field} must be an absolute HTTP or HTTPS URL")


def validate_records(records):
    """Validate the dataset schema and return the same list without modifying it.

    Raises ValueError for malformed records. Extra metadata is preserved.
    Explanation source and URL are optional, but must be supplied together.
    """
    if not isinstance(records, list):
        raise ValueError("dataset must be a list of records")
    for index, record in enumerate(records):
        label = f"record[{index}]"
        if not isinstance(record, dict):
            raise ValueError(f"{label} must be an object")
        for key in ("word", "reading", "evidence"):
            _nonempty_string(record.get(key), f"{label}.{key}")

        components = record.get("components")
        if not isinstance(components, list):
            raise ValueError(f"{label}.components must be a list of strings")
        for component_index, component in enumerate(components):
            _nonempty_string(component, f"{label}.components[{component_index}]")

        occurrences = record.get("occurrences")
        if not isinstance(occurrences, list) or not occurrences:
            raise ValueError(f"{label}.occurrences must be a nonempty list")
        for occurrence_index, occurrence in enumerate(occurrences):
            occurrence_label = f"{label}.occurrences[{occurrence_index}]"
            if not isinstance(occurrence, dict):
                raise ValueError(f"{occurrence_label} must be an object")
            for key in ("location", "excerpt"):
                _nonempty_string(occurrence.get(key), f"{occurrence_label}.{key}")
            _http_url(occurrence.get("url"), f"{occurrence_label}.url")

        source = record.get("explanation_source")
        url = record.get("explanation_url")
        if source is not None or url is not None:
            _nonempty_string(source, f"{label}.explanation_source")
            _http_url(url, f"{label}.explanation_url")
    return records


def load_records(path=DEFAULT_DATA):
    """Read and validate a UTF-8 JSON dataset; raise ValueError on failure."""
    try:
        records = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"Cannot load dataset {path!s}: {error}") from error
    return validate_records(records)


def lookup(records, term):
    """Return all exact word/component matches, preserving the record objects.

    The query is stripped and case-folded; recorded terms are case-folded only.
    Empty queries raise ValueError; non-string queries raise TypeError.
    """
    if not isinstance(term, str):
        raise TypeError("term must be a string")
    query = term.strip().casefold()
    if not query:
        raise ValueError("term must not be empty")
    validate_records(records)
    return [
        record
        for record in records
        if any(query == candidate.casefold() for candidate in [record["word"], *record["components"]])
    ]


def _print_matches(matches):
    """Render the recorded evidence without adding any interpretation."""
    for index, record in enumerate(matches):
        if index:
            print()
        print(record["word"])
        print(record["reading"])
        print(f"Evidence: {record['evidence']}")
        for passage in record["occurrences"]:
            print(f'  "{passage["excerpt"]}"')
            print(f'  {passage["location"]} | {passage["url"]}')
        if record.get("explanation_url"):
            print(f'  {record["explanation_source"]} | {record["explanation_url"]}')


def main(argv=None):
    """Run the CLI: exit 0 for success, 1 for no match, or 2 for invalid input."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("term", nargs="?", help="a recorded word or component, such as furious")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="JSON dataset path (default: bundled sample.json)")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of formatted text")
    parser.add_argument("--validate", action="store_true", help="validate the dataset and exit without searching")
    args = parser.parse_args(argv)
    if args.term is None and not args.validate:
        parser.error("term is required unless --validate is used")

    try:
        records = load_records(args.data)
        if args.validate:
            if args.json:
                print(json.dumps({"valid": True, "records": len(records)}, ensure_ascii=False))
            else:
                print(f"Validated {len(records)} records.")
            return 0
        matches = lookup(records, args.term)
    except (ValueError, TypeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(matches, ensure_ascii=False, indent=2))
    elif matches:
        _print_matches(matches)
    else:
        print(f"No entry in this dataset for {args.term!r}.")
    return 0 if matches else 1


if __name__ == "__main__":
    raise SystemExit(main())
