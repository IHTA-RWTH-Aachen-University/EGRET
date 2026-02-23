# ruff: noqa: T201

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
    config.reflection_order = 1
    config.diffraction_order = 1
    config.combined_order = 1

    config.pelican_config.combine_paths = False  # type: ignore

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
