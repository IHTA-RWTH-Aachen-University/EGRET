# EGRET

**E**ngine for **G**eometric **R**eflection and **E**dge diffraction **T**ransfer

![Tests](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/IHTA-RWTH-Aachen-University/EGRET/refs/heads/badges/ci/tests.json)
![Coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/IHTA-RWTH-Aachen-University/EGRET/refs/heads/badges/ci/coverage.json)
![doc-coverage](https://ihta.pages.rwth-aachen.de/simulation/egret/docstr_coverage_badge.svg)
[![Hatch project](https://img.shields.io/badge/%F0%9F%A5%9A-Hatch-4051b5.svg)](https://github.com/pypa/hatch)
[![linting - Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![types - Mypy](https://img.shields.io/badge/types-Mypy-blue.svg)](https://github.com/python/mypy)
[![License - Apache 2.0](https://img.shields.io/badge/license-Apache_2.0-9400d3.svg)](https://spdx.org/licenses/)

---

EGRET is a thin wrapper around [PIGEON](https://www.virtualacoustics.de/GA/projects.html#pigeon) and [PELICAN](https://www.virtualacoustics.de/GA/projects.html#pelican) to provide a Python interface for the simulation of urban sound propagation in static scenarios.
EGRET considers specular reflection and edge diffraction as well as air absorption, spread loss and propagation delay.

For a more in-depth documentation, please refer to the [documentation](https://ihta.pages.rwth-aachen.de/simulation/egret/).

## Pre-commit

This repository uses pre-commit to check that the code is formatted and linted correctly.
Make sure, that you have [pre-commit](https://pre-commit.com/) installed and run the following command to install the hooks:

```bash
pre-commit install
```
