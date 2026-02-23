"""Basic example for using the egret package."""

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import pyfar as pf

from egret.simulation_engine import SimulationConfig, SimulationEngine

cwd = Path.cwd()
file_directory = Path(__file__).parent

logging.getLogger("matplotlib").setLevel(logging.WARNING)
logging.getLogger("PIL").setLevel(logging.WARNING)


def main():
    """
    Run a basic example simulation using the egret package.

    In this example, a simple scene is simulated with two sources and a single receiver.
    The car source is in the shadow zone of one of the buildings and thus diffraction paths are the first to arrive at the receiver.
    Afterwards, the reflections from the other building will arrive.

    The trumpet source source is in the line of sight of the receiver and thus the direct sound will be the first to arrive, followed by the ground reflection and then the reflections from the buildings.
    In this example, all surfaces are set to be perfectly reflective and thus the ground reflection will be of of very similar level to the direct sound.

    The resulting impulse response will be stored in the working directory as `result_ir.wav` and the time-frequency plot will be stored as `time_freq_plot.png`.
    """
    config = SimulationConfig()
    config.reflection_order = 1
    config.diffraction_order = 1
    config.combined_order = 1

    working_dir = cwd / "egret_basic_example"
    engine = SimulationEngine(config=config, working_dir=working_dir)

    input_file = file_directory / "resources" / "scene.blend"

    result = engine.run_simulation_as_signal(input_file)

    labels = [f"{s} - {r}" for s in result[1] for r in result[2]]

    pf.plot.time_freq(result[0], label=labels)
    plt.legend()
    plt.savefig(working_dir / "time_freq_plot.png")
    plt.show()

    pf.io.write_audio(result[0].flatten(), working_dir / "result_ir.wav", overwrite=True)


if __name__ == "__main__":
    main()
