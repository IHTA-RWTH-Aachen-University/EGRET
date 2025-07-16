# SPDX-FileCopyrightText: 2025-present Pascal Palenda <ppa@akustik.rwth-aachen.de>
#
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np
import pigeon
import pyfar as pf
import xarray as xr
from pelican_exe import EXECUTABLE_PATH as PELICAN_EXE_PATH


@dataclass
class PelicanConfig:
    """Configuration for Pelican propagation simulation.

    This class contains the configuration for the Pelican propagation simulation.
    It mirrors the structure of the Pelican configuration, this is not yet generated from Pelican itself.
    As such, new parameters may not be available in this class until they are added manually.

    For more details on the available modules and their parameters, please refer to the Pelican documentation.
    """

    simulation_parameters: dict[str, Any] = field(
        default_factory=lambda: {
            "bins": 129,
            "speed_of_sound": 343.0,
            "sampling_rate": 44100.0,
            "eps_precision": 1e-6,
            "air_density": 1.2041,
            "air_temperature": 20.0,
            "humidity": 0.8,
            "static_pressure": 101325.0,
        }
    )
    """Simulation parameters for Pelican.

    This dictionary contains the parameters for the simulation, such as the number of bins, speed of sound, sampling rate, etc.
    """

    diffraction_config: dict[str, Any] = field(
        default_factory=lambda: {
            "type": "HOUTDDiffractionConfig",
        }
    )
    """Diffraction configuration for Pelican."""

    reflection_config: dict[str, Any] = field(
        default_factory=lambda: {
            "type": "BasicReflectionConfig",
        }
    )
    """Reflection configuration for Pelican."""

    air_attenuation_config: dict[str, Any] = field(
        default_factory=lambda: {
            "type": "AirAttenuationISO9613Config",
        }
    )
    """Air attenuation configuration for Pelican."""

    propagation_delay_config: dict[str, Any] = field(
        default_factory=lambda: {
            "type": "HomogeneousPropagationDelayConfig",
        }
    )
    """Propagation delay configuration for Pelican."""

    spreading_loss_config: dict[str, Any] = field(
        default_factory=lambda: {
            "type": "SpreadingLossKimConfig",
        }
    )
    """Spreading loss configuration for Pelican."""


@dataclass
class SimulationConfig:
    reflection_order: int = 1
    diffraction_order: int = 1
    combined_order: int = 1

    visualization_file: Path | None = None

    sampling_rate: int = 44100

    material_database: Path | None = None
    directivity_database: Path | None = None

    pelican_config: PelicanConfig | None = field(default_factory=lambda: PelicanConfig())


class SimulationEngine:
    def __init__(
        self,
        config: SimulationConfig | None = None,
        working_dir: str | Path | None = None,
    ):
        if config is None:
            self.config = SimulationConfig()
        else:
            self.config = config

        if working_dir is None:
            self._temp_dir = TemporaryDirectory(suffix=".egret_simulation")
            self.working_dir = Path(self._temp_dir.name)
        else:
            self._temp_dir = None
            self.working_dir = Path(working_dir)

        if self.config.material_database and not self.config.material_database.is_absolute():
            self.config.material_database = Path.cwd() / self.config.material_database

        if self.config.directivity_database and not self.config.directivity_database.is_absolute():
            self.config.directivity_database = Path.cwd() / self.config.directivity_database

        if not self.config.material_database or not self.config.material_database.exists():
            self.config.material_database = self.working_dir / "material_database"
            self.config.material_database.mkdir(parents=True, exist_ok=True)

        if not self.config.directivity_database or not self.config.directivity_database.exists():
            self.config.directivity_database = self.working_dir / "directivity_database"
            self.config.directivity_database.mkdir(parents=True, exist_ok=True)

    def run_simulation(self, input_geometry: Path | str) -> pf.Signal:
        result_file = self._run_path_simulation(input_geometry)

        if result_file is None or not result_file.exists():
            msg = f"Propagation paths file not found: {result_file}"
            raise FileNotFoundError(msg)

        return self._run_propagation_simulation(result_file)

    def _run_path_simulation(self, input_geometry: Path | str) -> Path:
        if isinstance(input_geometry, str):
            input_geometry = Path(input_geometry)

        pigeon_config = pigeon.PigeonConfig()

        pigeon_config.reflection_order = self.config.reflection_order
        pigeon_config.diffraction_order = self.config.diffraction_order
        pigeon_config.combined_order = self.config.combined_order

        pigeon_config.export_visualization = self.config.visualization_file is not None
        pigeon_config.visualization_file = self.config.visualization_file or self.working_dir / "visualization_file.dae"

        pigeon_config.material_database = self.config.material_database or self.working_dir / "material_database"
        pigeon_config.directivity_database = (
            self.config.directivity_database or self.working_dir / "directivity_database"
        )

        pigeon_config.geometry_file = input_geometry

        result_file = self.working_dir / "propagation_path.json"
        pigeon_config.result_file = result_file

        project = pigeon.PigeonProject(working_dir=self.working_dir, config=pigeon_config)

        project.run()

        return result_file

    def _run_propagation_simulation(self, propagation_paths_file: Path) -> pf.Signal:
        if self.config.pelican_config is None:
            self.config.pelican_config = PelicanConfig()

        pelican_config_file = self.working_dir / "pelican_config.json"

        self.config.pelican_config.simulation_parameters["sampling_rate"] = self.config.sampling_rate

        longest_path = self._determine_longest_path(propagation_paths_file)
        speed_of_sound = self.config.pelican_config.simulation_parameters.get("speed_of_sound", 343.0)
        required_samples = np.ceil(longest_path / speed_of_sound * self.config.sampling_rate)
        required_bins = int(2 ** np.ceil(np.log2(required_samples) - 1)) + 1

        if self.config.pelican_config.simulation_parameters["bins"] < required_bins:
            import warnings

            msg = f"Required number of bins ({required_bins}) is greater than the configured number of bins ({self.config.pelican_config.simulation_parameters['bins']}). Increasing the number of bins to the required value."

            warnings.warn(msg, UserWarning, stacklevel=2)
            self.config.pelican_config.simulation_parameters["bins"] = required_bins

        with pelican_config_file.open("w") as f:
            json.dump(asdict(self.config.pelican_config), f, indent=4)

        propagation_result_file = self.working_dir / "propagation_filters.nc"

        subprocess.run(
            [
                PELICAN_EXE_PATH,
                "-c",
                pelican_config_file,
                "-f",
                "ir",
                "-o",
                propagation_result_file,
                propagation_paths_file,
            ],
            check=True,
        )

        result_data = xr.open_dataset(propagation_result_file)

        if "impulse_response" not in result_data:
            msg = "The propagation result file does not contain the 'impulse_response' variable."
            raise ValueError(msg)

        impulse_response = result_data["impulse_response"].values
        sampling_rate = result_data["sampling_rate"].values[0]

        return pf.Signal(
            impulse_response,
            sampling_rate=sampling_rate,
        )

    def _determine_longest_path(self, propagation_paths_file: Path) -> float:
        longest_path = 0.0
        # open the propagation paths file as a json file
        with propagation_paths_file.open("r") as f:
            data = json.load(f)

        path_list = data.get("propagation_paths", [])

        for path in path_list:
            anchors = path.get("propagation_anchors", [])

            interaction_points = [anchor.get("interaction_point", [0.0, 0.0, 0.0]) for anchor in anchors]

            # calculate the sum  of  the euclidean distances of the interaction points
            interaction_points = np.array(interaction_points)
            if interaction_points.size > 0:
                longest_path = max(longest_path, np.linalg.norm(interaction_points, axis=1).sum())

        return longest_path
