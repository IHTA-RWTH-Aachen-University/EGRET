"""Example for using the egret package to run a simulation with an Ambisonics receiver."""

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
    """Run an example simulation using the egret package with an Ambisonics receiver.

    In this example, the basic example is extended by configuring the receiver to be an Ambisonics microphone array with order 2.
    The result of this example could then be used to auralize the impulse response using Ambisonics decoding and binaural rendering, or to analyze the spatial characteristics of the impulse response.

    The resulting impulse response will be stored in the working directory as `result_ir.wav` and the time-frequency plot will be stored as `time_freq_plot.png`.
    Note, that only the impulse response for a single source-receiver pair is stored as audio file, as the impulse response for an Ambisonics receiver is a multi-channel signal and thus cannot be easily stored in a single audio file.
    """
    config = SimulationConfig()
    config.reflection_order = 2
    config.diffraction_order = 2
    config.combined_order = 2

    config.pelican_config = pelican_config.PPE_Config()
    config.pelican_config.receiver_config = pelican_config.AmbisonicsConfig(order=2)

    working_dir = cwd / "egret_hoa_example"
    config.visualization_file = working_dir / "visualization.dae"
    engine = SimulationEngine(config=config, working_dir=working_dir)

    input_file = file_directory / "resources" / "scene.blend"

    result = engine.run_simulation_as_signal(input_file)

    source_id = 1
    receiver_id = 0

    pf.plot.time_freq(result[0][source_id, receiver_id])
    plt.title(f"Time-Frequency Plot for Source '{result[1][source_id]}' and Receiver '{result[2][receiver_id]}'")
    plt.savefig(working_dir / "time_freq_plot.png")
    plt.show()

    pf.io.write_audio(result[0][source_id, receiver_id], working_dir / "result_ir.wav", overwrite=True)


if __name__ == "__main__":
    main()
