# About this build

This documentation was built on **2026-12-24 10:31 UTC** from commit 109bb50 on branch master, for **keyboardstream2py 0.1.5** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.1.5) is behind the latest release on PyPI (0.1.6): `pip install keyboardstream2py` gives newer code than these docs describe.

## Source

|                     |                                             |
|---------------------|---------------------------------------------|
| Commit              | 109bb509cf74e7ef124eaa5ef3d0e73512e9b45c    |
| Branch              | master                                      |
| Tags at this commit | none                                        |
| Working tree        | clean                                       |
| Remote              | https://github.com/i2mint/keyboardstream2py |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/keyboardstream2py                                                      |
| Run          | 51565901266                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 109bb509cf74e7ef124eaa5ef3d0e73512e9b45c (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                             |
|---------------|-----------------------------|
| theme         | auto (Sphinx theme shibuya) |
| accent        | #5a479a                     |
| api_generator | autosummary                 |
| ignore        | tests/, scrap/, examples/   |
| agent_outputs | true                        |
| aggregates    | md                          |
| ai_artifacts  | true                        |

## Package on PyPI

Latest release: 0.1.6, newer than the documented version (0.1.5).

## Reproduce

```bash
git clone https://github.com/i2mint/keyboardstream2py && cd keyboardstream2py
git checkout 109bb509cf74e7ef124eaa5ef3d0e73512e9b45c
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
