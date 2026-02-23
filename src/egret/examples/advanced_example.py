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
    config = SimulationConfig()
    config.reflection_order = 2
    config.diffraction_order = 2
    config.combined_order = 2

    config.material_database = file_directory / "resources" / "materials"
    config.directivity_database = file_directory / "resources" / "directivity"

    working_dir = cwd / "egret_advanced_example"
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
