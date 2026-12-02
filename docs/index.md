# EGRET

![Tests](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/IHTA-RWTH-Aachen-University/EGRET/refs/heads/badges/ci/tests.json)
![Coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/IHTA-RWTH-Aachen-University/EGRET/refs/heads/badges/ci/coverage.json)
![doc-coverage](docstr_coverage_badge.svg)
[![Hatch project](https://img.shields.io/badge/%F0%9F%A5%9A-Hatch-4051b5.svg)](https://github.com/pypa/hatch)
[![linting - Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![types - Mypy](https://img.shields.io/badge/types-Mypy-blue.svg)](https://github.com/python/mypy)
[![License - Apache 2.0](https://img.shields.io/badge/license-Apache_2.0-9400d3.svg)](https://spdx.org/licenses/)

<figure markdown="span">
  ![](assets/egret_text.svg)
  **E**ngine for **G**eometric **R**eflection and **E**dge diffraction **T**ransfer
</figure>

EGRET is a thin wrapper around [PIGEON](https://www.virtualacoustics.de/GA/projects.html#pigeon) and [PELICAN](https://www.virtualacoustics.de/GA/projects.html#pelican) to provide a Python interface for the simulation of urban sound propagation in static scenarios.
EGRET considers specular reflection and edge diffraction as well as air absorption, spreading loss and propagation delay.

This site contains the documentation for the EGRET package, including [how to's](how_to/index.md), [API documentation](reference/egret/index.md) and [examples](reference/egret/examples/index.md).

## Installation

EGRET is distributed through the [IHTA Package Registry](https://git.rwth-aachen.de/ihta/ihta-package-registry){target="_blank"} and can be installed using pip:

```bash
pip install egret --index-url https://git.rwth-aachen.de/api/v4/projects/109567/packages/pypi/simple
```

Note, that since EGRET is a wrapper around PIGEON and PELICAN, it only works on Windows, because PIGEON and PELICAN only work on Windows.
Furthermore, due to the dependency on Blender the python version needs to be 3.11 exactly.

## Running examples

Once EGRET is installed, the examples can be run by executing the following command in the terminal:

```bash
egret-examples
```
