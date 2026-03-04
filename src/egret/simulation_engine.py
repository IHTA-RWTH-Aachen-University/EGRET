# SPDX-FileCopyrightText: 2025-present Pascal Palenda <ppa@akustik.rwth-aachen.de>
#
# SPDX-License-Identifier: Apache-2.0

"""Simulation engine for running propagation simulations using PIGEON and PELICAN."""

from __future__ import annotations

import json
import logging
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

from egret._detail.std_redirect import CaptureStderr, CaptureStdout

logger = logging.getLogger(__name__)


@dataclass
class PelicanConfig:
    """Configuration for Pelican propagation simulation.

    This class contains the configuration for the Pelican propagation simulation.
    It mirrors the structure of the Pelican configuration, this is not yet generated from Pelican itself.
    As such, new parameters may not be available in this class until they are added manually.

    For more details on the available modules and their parameters, please refer to the [Pelican documentation](https://git.rwth-aachen.de/ita/ITAPropagationModels/-/blob/master/idl/ppe_config.webidl?ref_type=heads){target="_blank"}.
    """

    simulation_parameters: dict[str, Any] = field(
        default_factory=lambda: {
            "bins": 2**10 + 1,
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

    directivity_db_search_path: Path | None = None
    """Search path for the directivity database.

    If set to None, the directivity database will be searched in the current working directory and its subdirectories.

    Available for pelican version 1.1.0 and later.
    """

    combine_paths: bool = True
    """Whether to combine paths with the same source and receiver into a single impulse response.

    Available for pelican version 1.1.0 and later.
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

    source_config: dict[str, Any] = field(
        default_factory=lambda: {
            "type": "SourceConfig",
        }
    )
    """Source configuration for Pelican.

    Available for pelican version 1.1.0 and later.
    """

    receiver_config: dict[str, Any] = field(
        default_factory=lambda: {
            "type": "PassthroughConfig",
        }
    )
    """Receiver configuration for Pelican.

    Available for pelican version 1.1.0 and later.
    """


@dataclass
class SimulationConfig:
    """Configuration for the simulation engine."""

    reflection_order: int = 1
    """Maximum reflection order for the simulation."""
    diffraction_order: int = 1
    """Maximum diffraction order for the simulation."""
    combined_order: int = 1
    """Maximum combined order for the simulation."""

    visualization_file: Path | None = None
    """File to export the visualization of the propagation paths.

    If set to None, no visualization will be exported.
    The file will be created in the working directory.
    """

    sampling_rate: int = 44100
    """Sampling rate for the simulation in Hz."""

    material_database: Path | None = None
    """Path to the material database.

    If set to None, a default material database will be created in the working directory.
    The default database will be created in a folder named 'material_database'.

    If a relative path is provided, it will be resolved relative to the current working directory.
    If an absolute path is provided, it will be used as is.
    """
    directivity_database: Path | None = None
    """Path to the directivity database.

    If set to None, a default directivity database will be created in the working directory.
    The default database will be created in a folder named 'directivity_database'.

    If a relative path is provided, it will be resolved relative to the current working directory.
    If an absolute path is provided, it will be used as is.
    """

    pelican_config: PelicanConfig | None = field(default_factory=lambda: PelicanConfig())
    """Configuration for the Pelican propagation simulation."""


class SimulationEngine:
    """Engine for running the simulation.

    This class is responsible for running the simulation using PIGEON and PELICAN libraries.
    It handles the configuration, running the path simulation, and running the propagation simulation.
    The results of the simulation are returned as a `pyfar.Signal` object.

    If no working directory is provided, a temporary directory will be created for the simulation.
    The temporary directory will be deleted when the `SimulationEngine` instance is deleted.
    If a working directory is provided, it will be created if it does not exist and used for the simulation.
    """

    _temp_dir: TemporaryDirectory | None = None
    """Temporary directory for the simulation.

    This directory is created if no working directory is provided.
    It will be deleted when the `SimulationEngine` instance is deleted.
    """
    working_dir: Path
    """Working directory for the simulation.

    This directory is created if it does not exist.
    """
    config: SimulationConfig
    """Configuration for the simulation engine.

    This configuration is used to set up the simulation parameters, such as reflection order, diffraction order, etc.
    If no configuration is provided, a default configuration will be used.
    """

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

        if self.config.material_database and not self.config.material_database.exists():
            msg = f"Material database does not exist: {self.config.material_database}"
            raise FileNotFoundError(msg)

        if self.config.directivity_database and not self.config.directivity_database.exists():
            msg = f"Directivity database does not exist: {self.config.directivity_database}"
            raise FileNotFoundError(msg)

        if not self.config.material_database:
            self.config.material_database = self.working_dir / "material_database"
            self.config.material_database.mkdir(parents=True, exist_ok=True)

        if not self.config.directivity_database:
            self.config.directivity_database = self.working_dir / "directivity_database"
            self.config.directivity_database.mkdir(parents=True, exist_ok=True)

        if not self.config.material_database.is_absolute():
            self.config.material_database = Path.cwd() / self.config.material_database

        if not self.config.directivity_database.is_absolute():
            self.config.directivity_database = Path.cwd() / self.config.directivity_database

        if (
            self.config.pelican_config
            and self.config.pelican_config.directivity_db_search_path is None
            and self.config.directivity_database is not None
        ):
            self.config.pelican_config.directivity_db_search_path = self.config.directivity_database

    def run_simulation_as_dataset(
        self,
        input_geometry: Path | str,
        *,
        sources: list[pigeon.PigeonSource] | None = None,
        receivers: list[pigeon.PigeonReceiver] | None = None,
    ) -> xr.Dataset:
        """Run the configured simulation with the given input geometry.

        As PIGEON is configured with the Blender option, the input geometry can be a Blender file (.blend).

        For the PELICAN simulation, if the configured number of bins is less than the required number of bins, it will be increased to an appropriate value.

        The result of the simulation is returned as an `xarray.Dataset` containing the impulse responses and associated metadata. The impulse responses are stored in a ragged array format, where the path axis is padded with NaN values to match the max number of the paths from any source-receiver pair.

        Danger:
            In the returned `xarray.Dataset`, the source-receiver mapping is _not_ sorted in any particular order.

        Args:
            input_geometry: Path to the input geometry file (e.g., a 3D model file).
        Returns:
            The result of the simulation as a `xarray.Dataset`.
        Raises:
            FileNotFoundError: If the propagation paths file is not found after running the path simulation
            ValueError: If the propagation result file does not contain the 'impulse_response' variable.
        """
        result_file = self._run_path_simulation(input_geometry, sources=sources, receivers=receivers)

        if result_file is None or not result_file.exists():
            msg = f"Propagation paths file not found: {result_file}"
            raise FileNotFoundError(msg)

        return self._run_propagation_simulation(result_file)

    def run_simulation_as_signal(
        self,
        input_geometry: Path | str,
        *,
        sources: list[pigeon.PigeonSource] | None = None,
        receivers: list[pigeon.PigeonReceiver] | None = None,
    ) -> tuple[pf.Signal, list[str], list[str], list[list[list[str]]] | None]:
        """Run the configured simulation with the given input geometry.

        As PIGEON is configured with the Blender option, the input geometry can be a Blender file (.blend).

        For the PELICAN simulation, if the configured number of bins is less than the required number of bins, it will be increased to an appropriate value.

        Danger:
            In the returned 'sources' and 'receivers', the source-receiver mapping is _not_ sorted in any particular order.

        Args:
            input_geometry: Path to the input geometry file (e.g., a 3D model file).
        Returns:
            The result of the simulation as a `pyfar.Signal`, along with lists of source and receiver names, and a list of path names if the simulation was run with separate paths.
        Raises:
            FileNotFoundError: If the propagation paths file is not found after running the path simulation
            ValueError: If the propagation result file does not contain the 'impulse_response' variable.
        """
        result_data = self.run_simulation_as_dataset(input_geometry, sources=sources, receivers=receivers)

        return self.convert_dataset_to_signal(result_data)

    def _run_path_simulation(
        self,
        input_geometry: Path | str,
        *,
        sources: list[pigeon.PigeonSource] | None = None,
        receivers: list[pigeon.PigeonReceiver] | None = None,
    ) -> Path:
        """Run the path simulation using PIGEON.

        Args:
            input_geometry: Path to the input geometry file (e.g., a 3D model file).
        Returns:
            Path to the resulting propagation paths file.
        Raises:
            FileNotFoundError: If the input geometry file does not exist.
            ValueError: If the input geometry file is not a valid path.
        """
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

        if sources is not None:
            pigeon_config.sources = sources

        if receivers is not None:
            pigeon_config.receivers = receivers

        project = pigeon.PigeonProject(working_dir=self.working_dir, config=pigeon_config)

        with CaptureStdout() as capture, CaptureStderr() as capture_err:
            project.run()

        if capture.lines.queue:
            logger.debug("Pigeon output:\n%s", "".join(capture.lines.queue))
        if capture_err.lines.queue:
            logger.error("Blender error output: %s", "".join(capture_err.lines.queue))

        return result_file

    def _run_propagation_simulation(self, propagation_paths_file: Path) -> xr.Dataset:
        """Run the propagation simulation using PELICAN.

        Args:
            propagation_paths_file: Path to the propagation paths file generated by the path simulation.
        Returns:
            The result of the propagation simulation as a `pyfar.Signal`.
        Raises:
            FileNotFoundError: If the propagation paths file does not exist.
            ValueError: If the propagation result file does not contain the 'impulse_response' variable
        """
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
            json.dump(asdict(self.config.pelican_config), f, indent=4, default=self._encode_default)

        propagation_result_file = self.working_dir / "propagation_filters.nc"

        captured_output = subprocess.run(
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
            capture_output=True,
            check=False,
        )
        if captured_output.returncode != 0:
            logger.error("Pelican failed with return code %d", captured_output.returncode)
            logger.error("Pelican error output: %s", captured_output.stderr.decode("utf-8"))
            logger.error("Pelican output:\n%s", captured_output.stdout.decode("utf-8"))
            msg = f"Pelican failed with return code {captured_output.returncode}"
            raise RuntimeError(msg)

        if captured_output.stderr:
            logger.error("Pelican error output: %s", captured_output.stderr.decode("utf-8"))
        if captured_output.stdout:
            logger.debug("Pelican output:\n%s", captured_output.stdout.decode("utf-8"))

        result_data = xr.open_dataset(propagation_result_file)

        if "impulse_response" not in result_data:
            msg = "The propagation result file does not contain the 'impulse_response' variable."
            raise ValueError(msg)

        return result_data

    @staticmethod
    def _determine_longest_path(propagation_paths_file: Path) -> float:
        """Determine the longest propagation path from the propagation paths file.

        Args:
            propagation_paths_file: Path to the propagation paths file.
        Returns:
            The longest propagation path in meters.
        Raises:
            FileNotFoundError: If the propagation paths file does not exist.
        """
        longest_path = 0.0

        if not propagation_paths_file.exists():
            msg = f"Propagation paths file not found: {propagation_paths_file}"
            raise FileNotFoundError(msg)

        # open the propagation paths file as a json file
        with propagation_paths_file.open("r") as f:
            data = json.load(f)

        path_list = data.get("propagation_paths", [])

        for path in path_list:
            anchors = path.get("propagation_anchors", [])

            interaction_points = [anchor.get("interaction_point", [0.0, 0.0, 0.0]) for anchor in anchors]

            interaction_point_matrix = np.array(interaction_points)
            if len(interaction_point_matrix) > 1:
                # Compute pairwise distances between consecutive points and sum them
                distances = np.linalg.norm(np.diff(interaction_point_matrix, axis=0), axis=1)
                longest_path = max(longest_path, np.sum(distances))

        return longest_path

    @staticmethod
    def convert_dataset_to_signal(
        dataset: xr.Dataset,
    ) -> tuple[pf.Signal, list[str], list[str], list[list[list[str]]] | None]:
        """Convert an xarray Dataset to a pyfar Signal.

        The xarray Dataset created from Pelican can contain NaN values for scenarios where different source-receiver pairs have different numbers of paths.
        The impulse response is stored in a ragged array format, where the path axis is padded with NaN values to match the max number of the paths from any source-receiver pair.
        In order to comply with the pyfar Signal format, all NaN values in the impulse response are replaced with zeros.

        Args:
            dataset: The xarray Dataset containing the simulation results.
        Returns:
            A tuple containing the pyfar Signal, a list of source names, a list of receiver names, and a list of path names if the simulation was run with separate paths, or None if the simulation was run with combined paths.
        """
        impulse_response = dataset["impulse_response"].values
        sampling_rate = dataset["sampling_rate"].values[0]
        sources_np = dataset["source"].values
        receivers_np = dataset["receiver"].values

        # replace all nan values in the impulse response with zeros
        impulse_response = np.nan_to_num(impulse_response)

        sources = [str(source) for source in sources_np]
        receivers = [str(receiver) for receiver in receivers_np]
        if "path_names" in dataset:
            channel_names_np = dataset["path_names"].values
            channel_names = channel_names_np.tolist()
        else:
            channel_names = None

        return (
            pf.Signal(
                impulse_response,
                sampling_rate=sampling_rate,
            ),
            sources,
            receivers,
            channel_names,
        )

    @staticmethod
    def _encode_default(obj):
        """Default encoder for JSON serialization.

        This is used to serialize Path objects as strings in the Pelican configuration.
        """
        if isinstance(obj, Path):
            return str(obj)  # serialize as plain string[web:57][web:63]
        msg = f"Type {type(obj)} not serializable"
        raise TypeError(msg)
