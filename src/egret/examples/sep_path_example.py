"""Example for using the egret package to run a simulation and separate path."""

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import pyfar as pf
from pelican import pelican_config

from egret.simulation_engine import SimulationConfig, SimulationEngine

cwd = Path.cwd()
file_directory = Path(__file__).parent

logging.getLogger("matplotlib").setLevel(logging.WARNING)
logging.getLogger("PIL").setLevel(logging.WARNING)


def main():
    """Run an example simulation using the egret package and separate paths.

    This example is similar to the basic example, but the `combine_paths` option is set to `False` in the Pelican configuration, which means that the paths will not be combined into a single signal and instead will be returned separately.
    This can be useful for analyzing the individual paths and their contributions to the overall impulse response, or for adapting the utilized paths after the simulation without having to rerun the entire simulation.

    The plot will show the time-frequency representation of the individual paths.

    Furthermore, the example shows how the paths can be combined after the simulation is complete.

    The resulting impulse response will be stored in the working directory as `result_ir.wav` and the time-frequency plot will be stored as `time_freq_plot.png`.
    """

    config = SimulationConfig()
    config.reflection_order = 2
    config.diffraction_order = 2
    config.combined_order = 2

    config.pelican_config = pelican_config.PPE_Config()
    config.pelican_config.combine_paths = False

    working_dir = cwd / "egret_sep_path_example"
    engine = SimulationEngine(config=config, working_dir=working_dir)

    input_file = file_directory / "resources" / "scene.blend"

    result = engine.run_simulation_as_signal(input_file)

    if result[3] is None:
        msg = "The simulation did not return path information. Please check the log for errors."
        raise ValueError(msg)

    for i, src in enumerate(result[1]):
        for j, rec in enumerate(result[2]):
            print(f"Source: '{src}' -- Receiver: '{rec}'")
            print("Paths:")
            for path in result[3][i][j]:
                print(f"  - {path}")
            print("-" * 60)

    labels = [name for src in result[3] for rec in src for name in rec]

    pf.plot.time_freq(result[0], label=labels)
    plt.legend()
    plt.savefig(working_dir / "time_freq_plot.png")
    plt.show()

    combined_result = result[0]
    combined_result.time = combined_result.time.sum(axis=-2)  # second to last axis is the path axis

    pf.io.write_audio(combined_result.flatten(), working_dir / "result_ir.wav", overwrite=True)


if __name__ == "__main__":
    main()
