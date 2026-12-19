# U.S. Municipal Door-to-Door Soliciting Rules Dataset

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25432126.svg)](https://doi.org/10.5281/zenodo.25432126)

Door-to-door soliciting, peddling and solicitor-permit rules for **426 U.S. municipalities across 40 states**, compiled by **KnockFiber Research** from published municipal codes.

Canonical source: <https://www.knockfiber.com/research/door-to-door-soliciting-rules>

This repository is a machine-readable mirror of the dataset published on the canonical page. The canonical page is authoritative; if this mirror and the canonical page ever differ, the canonical page takes precedence.

## License and attribution

The dataset is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). See [LICENSE](LICENSE).

You may share and adapt the data for any purpose, including commercially, provided you give appropriate credit. Suggested attribution:

> KnockFiber Research, *U.S. Municipal Door-to-Door Soliciting Rules Dataset*, https://www.knockfiber.com/research/door-to-door-soliciting-rules (CC BY 4.0)

## Scope

- One row per municipality.
- Each row records the governing code section, the codification version read, the quoted operative clause, the source host and URL, the date the source was read, hours and posted-sign rules, permit or registration mechanics, and a plain-language note.
- Sources were read between 2026-10-19 and 2026-10-30.
- Municipal codes change. Always confirm current requirements with the municipality before relying on a row.

### Rule classes

| `class` | Meaning |
| --- | --- |
| `permit_required` | A solicitor permit is required before door-to-door soliciting. |
| `registration_required` | Registration, a certificate or a license is required. |
| `barred` | Uninvited door-to-door soliciting at residences is prohibited. |
| `hours_or_sign_rules` | Mainly hours-of-day limits or posted no-soliciting sign rules apply. |
| `unclear_ask_clerk` | The code does not clearly settle the question; confirm with the municipal clerk. |
| `not_online` | The governing code was not available online when read. |

## Files

| File | Description |
| --- | --- |
| [`data/us-d2d-soliciting-rules.csv`](data/us-d2d-soliciting-rules.csv) | Master CSV, byte-for-byte copy of the [published CSV](https://www.knockfiber.com/research/data/door-to-door-soliciting-rules.csv). |
| [`data/us-d2d-soliciting-rules.json`](data/us-d2d-soliciting-rules.json) | JSON version with license, source, retrieval date, row count, SHA-256 and all records. |
| [`data/states/`](data/states/) | One CSV per state (40 files), same columns as the master CSV. |
| [`datapackage.json`](datapackage.json) | [Frictionless Data Package](https://datapackage.org/) descriptor with the field schema. |
| [`CITATION.cff`](CITATION.cff) | Citation metadata (Citation File Format 1.2.0). |
| [`CHANGELOG.md`](CHANGELOG.md) | Dated record of dataset versions and SHA-256 hashes. |

## Columns

| Column | Description |
| --- | --- |
| `id` | Stable record identifier, `<state>-<town>` in lowercase. |
| `state` | Two-letter USPS state abbreviation. |
| `state_name` | Full state name. |
| `town` | Municipality name. |
| `county` | County in which the municipality is located. |
| `class` | Rule classification (see table above). |
| `code_section` | Municipal code chapter, article and section governing door-to-door soliciting. |
| `instrument` | Codification or supplement version of the code that was read. |
| `quote` | Quoted operative clause from the municipal code. |
| `host` | Host of the published municipal code. |
| `url` | URL of the source code section. |
| `as_read` | Date (YYYY-MM-DD) on which the source was read. |
| `hours_or_sign_rule` | Hours-of-day limits and posted no-soliciting sign rules, if any. |
| `permit_mechanics` | Permit, registration or license mechanics described in the code, if any. |
| `public_note` | Plain-language summary of what the code provides. |

## How to cite

```
KnockFiber Research (2026). U.S. Municipal Door-to-Door Soliciting Rules Dataset.
https://www.knockfiber.com/research/door-to-door-soliciting-rules
```

This dataset is archived on Zenodo. Use the Concept DOI to cite all versions; use the Version DOI to cite a specific release.

- Concept DOI (all versions): [10.5281/zenodo.25432126](https://doi.org/10.5281/zenodo.25432126)
- Version DOI (`v2026.12`): [10.5281/zenodo.25432127](https://doi.org/10.5281/zenodo.25432127) ([Zenodo record](https://zenodo.org/records/25432127))

BibTeX (all versions):

```bibtex
@misc{knockfiber_research_2026_d2d_rules,
  author    = {{KnockFiber Research}},
  title     = {U.S. Municipal Door-to-Door Soliciting Rules Dataset},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25432126},
  url       = {https://doi.org/10.5281/zenodo.25432126}
}
```

BibTeX (`v2026.12`):

```bibtex
@misc{knockfiber_research_2026_d2d_rules_v2026_12,
  author    = {{KnockFiber Research}},
  title     = {U.S. Municipal Door-to-Door Soliciting Rules Dataset},
  year      = {2026},
  version   = {v2026.12},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25432127},
  url       = {https://doi.org/10.5281/zenodo.25432127}
}
```

## Updates

A scheduled check runs monthly on the 1st. It downloads the published CSV, verifies the header and that the file holds at least 426 towns across at least 40 states, and compares its SHA-256 with the committed copy. When the published CSV changes, the master CSV, JSON, per-state CSVs and `datapackage.json` are regenerated and a dated entry is added to the changelog.

To verify the mirror locally:

```
python3 scripts/sync_and_validate.py --check
python3 scripts/guardrail_check.py
```
