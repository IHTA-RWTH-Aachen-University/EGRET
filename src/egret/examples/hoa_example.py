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

    config.pelican_config.receiver_config = {  # type: ignore
        "type": "AmbisonicsConfig",
        "order": 2,
    }

    working_dir = cwd / "egret_hoa_example"
    config.visualization_file = working_dir / "visualization.dae"  # type: ignore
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
