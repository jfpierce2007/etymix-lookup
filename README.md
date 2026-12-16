# Etymix Lookup

An open-source, offline lookup tool for literary wordplay records. Search a recorded word or one of its proposed components, then inspect the passages and explanation attached to that record.

This component grew out of Etymix's standalone Python lookup example. It uses the Python standard library and runs without an account, API key, or network connection.

## Quick start

Use Python 3.10 or later. Download or clone this repository, then run:

```sh
python lookup.py furious
python lookup.py vorpal
python lookup.py furious --json
python lookup.py --validate
python lookup.py --list
python -m unittest -v
```

The first query finds **frumious**, whose recorded components are *fuming* and *furious*. The output includes a quotation from *Jabberwocky* and a reference to Carroll's own explanation in the preface to *The Hunting of the Snark*.

The **vorpal** record preserves two textual occurrences while leaving the derivation open. Looking up a word does not turn a proposed reading into an established etymology.

## Use your own records

```sh
python lookup.py your-word --data records.json
python lookup.py your-word --data records.json --json
python lookup.py --data records.json --validate
python lookup.py --data records.json --list
```

The input is a UTF-8 JSON array. The supplied `sample.json` is a complete example. Each record has these fields:

| Field | Meaning |
| --- | --- |
| `word` | The recorded spelling. |
| `components` | A list of proposed component spellings; may be empty. |
| `reading` | The recorded explanation or reading. |
| `evidence` | A description of the evidence supporting that reading. |
| `occurrences` | One or more objects containing `location`, `excerpt`, and an HTTP(S) `url`. |
| `explanation_source` | Optional source label, or `null`. |
| `explanation_url` | Optional HTTP(S) URL, or `null`; provide it together with `explanation_source`. |

Additional metadata is retained. The validator checks structure and URL syntax; it does not visit links or verify the truth of a reading.

Matching compares the query and each recorded word or component after the same normalization: Unicode composition (NFC), apostrophe style (’ and ' match), runs of whitespace, and case (Unicode case folding). Nothing else is changed: accents, punctuation such as `=`, and word divisions must match as recorded. It matches only complete recorded words or components. It does not invent word divisions, perform fuzzy matching, or infer new meanings. Multiple matching records are all returned.

`--list` prints every recorded word with its components, in dataset order, so you can see what a dataset can retrieve. With `--json` it prints an array of `{"word", "components"}` objects.

## Python API

```python
from lookup import load_records, lookup

records = load_records("sample.json")
for record in lookup(records, "furious"):
    print(record["word"], record["evidence"])
```

`validate_records(records)` checks an in-memory corpus and returns that same list when valid. `list_terms(records)` returns each record's word and components. `normalize(text)` returns the comparison key used for matching. Malformed corpora raise `ValueError`. The CLI prints clear error messages instead of tracebacks for ordinary input and file errors.

Exit codes: `0` for a successful lookup, listing, or validation, `1` for no lookup matches, and `2` for invalid input. With `--json`, an unsuccessful lookup prints `[]`. Validation takes precedence when `--validate` is supplied. A term cannot be combined with `--list`.

## Public scope

This repository contains the open-source lookup component, public-domain examples, documentation, and tests. The Etymix interpretation engine, application designs, and private research corpora are separate and are not included or licensed by this repository.

This is a small initial public release. Its current scope is exact retrieval and record validation; it makes no claim of broad adoption or automated interpretation accuracy.

## Sample sources

The examples quote Lewis Carroll's public-domain writing:

- [Jabberwocky — Academy of American Poets](https://poets.org/poem/jabberwocky/print)
- [The Hunting of the Snark, preface](https://schnark.github.io/lewis-carroll/html/texts/the-hunting-of-the-snark.html)

The sample's descriptions and metadata are supplied with the project. The underlying public-domain quotations retain that status.

## Contributing and license

Bug reports, documentation improvements, and small, tested changes are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

Maintained by Joel Pierce. The code, documentation, and original sample annotations in this repository are released under the [MIT License](LICENSE).
