# Contributing to Etymix Lookup

Use Python 3.10 or later. No third-party packages are required.

```sh
python -m unittest -v
python lookup.py --validate
python lookup.py furious --json
python lookup.py --list
```

The same checks run on GitHub Actions for every push and pull request, on Python 3.10 and 3.13.

For a bug report, include the command, expected result, observed result, and a small reproducible input. Use text you have permission to share. Avoid private documents, credentials, and restricted research datasets.

Pull requests should keep the source references attached to their records, retain the distinction between textual evidence and interpretation, and include a test for changed behavior. Unknown or unresolved readings should stay explicitly unresolved.

Discuss larger format or matching changes first. This tool currently does exact retrieval over a JSON array. Fuzzy retrieval, automated interpretation, and the proprietary Etymix engine are outside its current scope.
