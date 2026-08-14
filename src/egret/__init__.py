# SPDX-FileCopyrightText: 2025-present Pascal Palenda <ppa@akustik.rwth-aachen.de>
#
# SPDX-License-Identifier: Apache-2.0

"""
EGRET provides a convenience wrapper around the PIGEON propagation path simulation engine and the PELICAN sound propagation simulation engine.
It allows to run a full simulation workflow from 3D model to sound propagation results as impulse responses.
"""

from pigeon.pigeon_config import PigeonReceiver as Receiver
from pigeon.pigeon_config import PigeonSource as Source

from egret.simulation_engine import PelicanConfig, SimulationConfig, SimulationEngine

__all__ = [
    "PelicanConfig",
    "Receiver",
    "SimulationConfig",
    "SimulationEngine",
    "Source",
]
