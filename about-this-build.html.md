# About this build

This documentation was built on **2026-12-24 05:19 UTC** from commit 543fa08 on branch main, for **tituli 0.0.23** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.23) is behind the latest release on PyPI (0.0.24): `pip install tituli` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 543fa08f5a46e1797a6f7161f180778b07dbe18c |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/tituli       |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/tituli                                                               |
| Run          | 51516290977                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 543fa08f5a46e1797a6f7161f180778b07dbe18c (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme sphinxawesome_theme) |
| accent        | #654394                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.0.24, newer than the documented version (0.0.23).

## Reproduce

```bash
git clone https://github.com/reeleehq/tituli && cd tituli
git checkout 543fa08f5a46e1797a6f7161f180778b07dbe18c
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
