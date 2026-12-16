"""Behavioral checks for the public sample lookup and its command-line interface."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import lookup as sample_lookup


ROOT = Path(__file__).resolve().parent


def sample_record(word="sample", components=None):
    """Synthetic data for validation tests; no external source is fetched."""
    return {
        "word": word,
        "components": [] if components is None else components,
        "reading": "A synthetic test record.",
        "evidence": "Test fixture only",
        "occurrences": [{
            "location": "Synthetic example, line 1",
            "excerpt": "A sample appears here.",
            "url": "https://example.com/sample",
        }],
    }


class LookupTests(unittest.TestCase):
    def setUp(self):
        self.records = sample_lookup.load_records(ROOT / "sample.json")

    def test_sample_word_retains_its_recorded_evidence(self):
        matches = sample_lookup.lookup(self.records, "frumious")
        self.assertEqual(matches, [self.records[0]])
        self.assertEqual(matches[0]["evidence"], "Author's explanation")

    def test_each_recorded_component_matches_the_whole_record(self):
        for query in ("fuming", "furious"):
            with self.subTest(query=query):
                self.assertEqual(sample_lookup.lookup(self.records, query), [self.records[0]])

    def test_query_case_and_outer_whitespace_are_ignored(self):
        self.assertEqual(sample_lookup.lookup(self.records, " \tVORPAL\n"), [self.records[1]])
        self.assertEqual(len(self.records[1]["occurrences"]), 2)

    def test_no_substring_fuzzy_or_unrecorded_component_inference(self):
        for query in ("vor", "furio", "frumiuos", "sword", "blade"):
            with self.subTest(query=query):
                self.assertEqual(sample_lookup.lookup(self.records, query), [])

    def test_all_hits_are_returned_in_order_without_rewriting_evidence(self):
        first = sample_record("first", ["shared"])
        second = sample_record("second", ["shared"])
        second["evidence"] = "A separate synthetic account"
        records = [first, second]
        before = copy.deepcopy(records)
        self.assertEqual(sample_lookup.lookup(records, "shared"), before)
        self.assertEqual(records, before)

    def test_casefold_supports_unicode_words(self):
        record = sample_record("Straße")
        self.assertEqual(sample_lookup.lookup([record], "STRASSE"), [record])

    def test_apostrophe_style_is_ignored_in_both_directions(self):
        curly = sample_record("o\u2019er")
        straight = sample_record("ne'er", ["o'erfeeled"])
        records = [curly, straight]
        self.assertEqual(sample_lookup.lookup(records, "o'er"), [curly])
        self.assertEqual(sample_lookup.lookup(records, "NE\u2019ER"), [straight])
        self.assertEqual(sample_lookup.lookup(records, "o\u2018erfeeled"), [straight])

    def test_unicode_composition_and_inner_whitespace_are_ignored(self):
        composed = sample_record("caf\u00e9 noir")
        self.assertEqual(sample_lookup.lookup([composed], "cafe\u0301   NOIR"), [composed])
        self.assertEqual(sample_lookup.lookup([sample_record("cafe\u0301")], "caf\u00e9"), [sample_record("cafe\u0301")])

    def test_normalization_does_not_drop_accents_or_punctuation(self):
        records = [sample_record("caf\u00e9"), sample_record("water=lilies")]
        for query in ("cafe", "water lilies", "waterlilies", "caf\u00e9!"):
            with self.subTest(query=query):
                self.assertEqual(sample_lookup.lookup(records, query), [])

    def test_list_terms_returns_words_and_components_in_order(self):
        self.assertEqual(sample_lookup.list_terms(self.records), [
            {"word": "frumious", "components": ["fuming", "furious"]},
            {"word": "vorpal", "components": []},
        ])

    def test_validation_preserves_extra_fields_and_optional_nulls(self):
        record = sample_record()
        record.update({"explanation_source": None, "explanation_url": None,
                       "editorial_note": {"reviewed": False}})
        records = [record]
        self.assertEqual(sample_lookup.validate_records(records), records)
        self.assertEqual(sample_lookup.validate_records([sample_record()]), [sample_record()])

    def test_malformed_record_shapes_are_rejected(self):
        invalid = [None, {}, "records", [None], ["record"]]
        for field, value in (
            ("word", " "), ("word", 42), ("components", "sample"),
            ("components", [""]), ("components", [None]),
            ("reading", ""), ("evidence", None), ("occurrences", []),
            ("occurrences", [{}]), ("occurrences", ["passage"]),
        ):
            record = sample_record()
            record[field] = value
            invalid.append([record])
        missing = sample_record()
        del missing["evidence"]
        invalid.append([missing])
        for records in invalid:
            with self.subTest(records=records):
                with self.assertRaises(ValueError):
                    sample_lookup.validate_records(records)

    def test_occurrence_fields_and_url_syntax_are_validated(self):
        for field, value in (
            ("location", ""), ("excerpt", " "), ("url", None),
            ("url", "file:///tmp/sample"), ("url", "javascript:alert(1)"),
            ("url", "https://"),
        ):
            record = sample_record()
            record["occurrences"][0][field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    sample_lookup.validate_records([record])

    def test_explanation_fields_must_form_a_valid_pair(self):
        for extra in (
            {"explanation_source": "Synthetic explanation"},
            {"explanation_url": "https://example.com/explanation"},
            {"explanation_source": None, "explanation_url": "https://example.com/explanation"},
            {"explanation_source": "Synthetic explanation", "explanation_url": "ftp://example.com/a"},
        ):
            with self.subTest(extra=extra):
                with self.assertRaises(ValueError):
                    sample_lookup.validate_records([{**sample_record(), **extra}])
        record = {**sample_record(), "explanation_source": "Synthetic explanation",
                  "explanation_url": "https://example.com/explanation"}
        self.assertEqual(sample_lookup.validate_records([record]), [record])


class CommandLineTests(unittest.TestCase):
    def run_cli(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, str(ROOT / "lookup.py"), *args],
            cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=False,
        )

    def test_default_data_is_resolved_beside_module_from_another_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_cli("furious", cwd=directory)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("frumious", result.stdout)
        self.assertIn("The Hunting of the Snark", result.stdout)

    def test_json_hits_are_valid_json_with_the_original_source_records(self):
        result = self.run_cli("vorpal", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [sample_lookup.load_records(ROOT / "sample.json")[1]])

    def test_json_no_hit_returns_empty_array_and_exit_one(self):
        result = self.run_cli("not-in-this-sample", "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout), [])

    def test_validation_runs_without_a_term(self):
        result = self.run_cli("--validate")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_alternate_data_file_controls_lookup(self):
        record = sample_record("testing", ["fixture"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "custom.json"
            path.write_text(json.dumps([record]), encoding="utf-8")
            result = self.run_cli("fixture", "--data", str(path), "--json")
            self.assertEqual(sample_lookup.load_records(path), [record])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [record])

    def test_invalid_json_invalid_schema_and_missing_files_exit_two(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            for contents in ("{", json.dumps([{"word": "incomplete"}])):
                path.write_text(contents, encoding="utf-8")
                result = self.run_cli("sample", "--data", str(path))
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stderr.strip())
                self.assertNotIn("Traceback", result.stderr)
            result = self.run_cli("sample", "--data", str(Path(directory) / "missing.json"))
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)

    def test_list_prints_words_with_components(self):
        result = self.run_cli("--list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["frumious: fuming, furious", "vorpal"])

    def test_list_json_and_errors(self):
        result = self.run_cli("--list", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)[0], {"word": "frumious", "components": ["fuming", "furious"]})
        result = self.run_cli("furious", "--list")
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            path.write_text(json.dumps([{"word": "incomplete"}]), encoding="utf-8")
            result = self.run_cli("--list", "--data", str(path))
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)

    def test_curly_apostrophe_query_from_the_command_line(self):
        record = sample_record("o'er")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "records.json"
            path.write_text(json.dumps([record]), encoding="utf-8")
            result = self.run_cli("O\u2019ER", "--data", str(path), "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [record])

    def test_missing_or_blank_terms_are_input_errors(self):
        for args in ((), ("",), (" \t",)):
            with self.subTest(args=args):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stderr.strip())


if __name__ == "__main__":
    unittest.main()
