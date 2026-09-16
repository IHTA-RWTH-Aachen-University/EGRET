# SPDX-FileCopyrightText: 2025-present Pascal Palenda <ppa@akustik.rwth-aachen.de>
#
# SPDX-License-Identifier: Apache-2.0

import json
import warnings
from pathlib import Path

import numpy as np
import pyfar as pf
import pytest
import xarray as xr
from pelican import pelican_config

import egret


def test_simulation_engine_init_default():
    sim_engine = egret.SimulationEngine()
    assert sim_engine.config is not None
    assert sim_engine._temp_dir is not None
    assert sim_engine.working_dir is not None
    assert sim_engine.working_dir == Path(sim_engine._temp_dir.name)


def test_simulation_engine_init_custom_config():
    custom_config = egret.SimulationConfig(
        reflection_order=2,
        diffraction_order=2,
        combined_order=2,
    )
    sim_engine = egret.SimulationEngine(config=custom_config)
    assert sim_engine.config is not None
    assert sim_engine.config.reflection_order == 2
    assert sim_engine.config.diffraction_order == 2
    assert sim_engine.config.combined_order == 2


def test_simulation_engine_working_directory():
    sim_engine = egret.SimulationEngine(working_dir=Path("custom_working_dir"))
    assert sim_engine.working_dir is not None
    assert sim_engine.working_dir == Path("custom_working_dir")


def test_simulation_engine_database_resolve(tmpdir):
    material_db = Path(tmpdir) / "test_materials"
    directivity_db = Path(tmpdir) / "test_directivities"
    material_db.mkdir(parents=True, exist_ok=True)
    directivity_db.mkdir(parents=True, exist_ok=True)
    sim_config = egret.SimulationConfig(
        material_database=material_db,
        directivity_database=directivity_db,
    )
    sim_engine = egret.SimulationEngine(config=sim_config)

    assert sim_engine.config.material_database == material_db
    assert sim_engine.config.directivity_database == directivity_db


def test_simulation_engine_database_not_exist(tmpdir):
    material_db = Path(tmpdir) / "non_existent_materials"
    directivity_db = Path(tmpdir) / "non_existent_directivities"
    sim_config = egret.SimulationConfig(
        material_database=material_db,
        directivity_database=directivity_db,
    )

    with pytest.raises(FileNotFoundError, match="Material database does not exist"):
        egret.SimulationEngine(config=sim_config)

    material_db.mkdir(parents=True, exist_ok=True)

    with pytest.raises(FileNotFoundError, match="Directivity database does not exist"):
        egret.SimulationEngine(config=sim_config)


def test_simulation_engine__run_path_simulation(mocker, tmpdir):
    working_dir = Path(tmpdir) / "test_working_dir"
    material_database = Path(tmpdir) / "test_materials"
    directivity_database = Path(tmpdir) / "test_directivities"
    material_database.mkdir(parents=True, exist_ok=True)
    directivity_database.mkdir(parents=True, exist_ok=True)

    sim_config = egret.SimulationConfig()
    sim_config.combined_order = 2
    sim_config.reflection_order = 2
    sim_config.diffraction_order = 2
    sim_config.visualization_file = Path("test_visualization.blend")
    sim_config.material_database = material_database
    sim_config.directivity_database = directivity_database

    sim_engine = egret.SimulationEngine(config=sim_config, working_dir=working_dir)
    input_file = "test_input.blend"

    mock_project = mocker.patch("egret.simulation_engine.pigeon.PigeonProject")
    mock_run = mock_project.return_value.run

    result = sim_engine._run_path_simulation(input_file)
    assert result == working_dir / "propagation_path.json"

    assert mock_run.call_count == 1
    assert mock_project.call_count == 1
    call_args = mock_project.call_args

    assert call_args.kwargs["working_dir"] == sim_engine.working_dir
    pigeon_config = call_args.kwargs["config"]
    assert pigeon_config is not None
    assert pigeon_config.combined_order == 2
    assert pigeon_config.reflection_order == 2
    assert pigeon_config.diffraction_order == 2
    assert pigeon_config.export_visualization
    assert pigeon_config.visualization_file == Path("test_visualization.blend")
    assert pigeon_config.material_database == material_database
    assert pigeon_config.directivity_database == directivity_database


def test_simulation_engine__run_propagation_simulation(mocker, tmpdir):
    mock_subprocess = mocker.patch("pelican.pelican_project.subprocess.run")
    mock_subprocess.return_value.stdout = b"Simulation completed successfully."
    mock_subprocess.return_value.stderr = b"Error during simulation."
    mock_subprocess.return_value.returncode = 0

    mock_xr_open = mocker.patch("egret.simulation_engine.xr.open_dataset")
    test_data = np.random.rand(1024, 2, 4)
    mock_xr_open.return_value = xr.Dataset(
        {
            "impulse_response": (["T", "R", "S"], test_data),
            "sampling_rate": np.array([2000]),
            "source": np.array(["Source1", "Source2"]),
            "receiver": np.array(["Receiver1", "Receiver2", "Receiver3"]),
        }
    )

    mock_longest_path = mocker.patch("egret.simulation_engine.SimulationEngine._determine_longest_path")
    mock_longest_path.return_value = 100.0

    working_dir = Path(tmpdir)
    sim_config = egret.SimulationConfig()
    sim_config.pelican_config = None
    sim_config.sampling_rate = 96000

    sim_engine = egret.SimulationEngine(config=sim_config, working_dir=working_dir)

    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        result = sim_engine._run_propagation_simulation(Path("foobar"))
        assert any("Increasing the number of bins" in str(warn.message) for warn in w)
    assert sim_engine.config.pelican_config is not None
    assert sim_engine.config.pelican_config.simulation_parameters is not None
    assert sim_engine.config.pelican_config.simulation_parameters.bins is not None
    default_bins = pelican_config.SimulationParameters().bins
    assert default_bins is not None
    assert sim_engine.config.pelican_config.simulation_parameters.bins > default_bins
    assert sim_engine.config.pelican_config.simulation_parameters.sampling_rate == 96000

    assert mock_subprocess.call_count == 1
    subprocess_cmds = mock_subprocess.call_args.args[0]
    # check that there is a "-c" argument with the pelican config file
    assert "-c" in subprocess_cmds
    # check that after the "-c" argument there is the pelican config file
    pelican_config_file = working_dir / "pelican_config.json"
    assert pelican_config_file in subprocess_cmds
    assert pelican_config_file.exists()

    assert mock_xr_open.call_count == 1
    assert mock_longest_path.call_count == 1

    assert result is not None
    assert isinstance(result, xr.Dataset)
    np.testing.assert_allclose(result["impulse_response"].values, test_data)


def test_simulation_engine__run_propagation_simulation_unsupported_pelican_result(
    mocker,
):
    mock_subprocess = mocker.patch("pelican.pelican_project.subprocess.run")
    mock_subprocess.return_value.stdout = b"Simulation completed successfully."
    mock_subprocess.return_value.stderr = b"Error during simulation."
    mock_subprocess.return_value.returncode = 0

    mock_xr_open = mocker.patch("egret.simulation_engine.xr.open_dataset")
    test_data = np.random.rand(1024, 2, 4)
    mock_xr_open.return_value = xr.Dataset(
        {
            "not_impulse_response": (["T", "R", "S"], test_data),
            "sampling_rate": np.array([2000]),
        }
    )

    mock_longest_path = mocker.patch("egret.simulation_engine.SimulationEngine._determine_longest_path")
    mock_longest_path.return_value = 100.0

    sim_engine = egret.SimulationEngine()

    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        with pytest.raises(ValueError, match="does not contain the 'impulse_response' variable"):
            sim_engine._run_propagation_simulation(Path("foobar"))
        assert any("Increasing the number of bins" in str(warn.message) for warn in w)


def test_simulation_engine__determine_longest_path(mocker):
    test_data = {
        "propagation_paths": [
            {  # Single interaction point, should not cause errors
                "propagation_anchors": [
                    {"interaction_point": [0.0, 0.0, 0.0]},
                ]
            },
            {
                "propagation_anchors": [
                    {"interaction_point": [0.0, 0.0, 0.0]},
                    {"interaction_point": [10.0, 0.0, 0.0]},
                ]
            },
            {
                "propagation_anchors": [
                    {"interaction_point": [0.0, 0.0, 0.0]},
                    {"interaction_point": [10.0, 0.0, 0.0]},
                    {"interaction_point": [10.0, 10.0, 0.0]},
                ]
            },
        ]
    }

    mocked_input_file = mocker.Mock()
    mocked_input_file.exists.return_value = True
    mocked_input_file.open = mocker.mock_open(read_data=json.dumps(test_data))

    longest_path = egret.SimulationEngine._determine_longest_path(mocked_input_file)
    assert longest_path == 20.0


def test_simulation_engine__determine_longest_path_file_not_found(mocker):
    mocked_input_file = mocker.Mock()
    mocked_input_file.exists.return_value = False

    with pytest.raises(FileNotFoundError):
        egret.SimulationEngine._determine_longest_path(mocked_input_file)


def test_simulation_engine_run_simulation(tmpdir):
    resource_dir = Path(__file__).parent / "resources"
    input_file = resource_dir / "ground.blend"

    sim_engine = egret.SimulationEngine(working_dir=Path(tmpdir))

    source = egret.Source(
        name="foo",
        position=(0, 1, 0),
    )
    receiver = egret.Receiver(
        name="bar",
        position=(1, 0, 0),
    )

    result = sim_engine.run_simulation_as_signal(input_file, sources=[source], receivers=[receiver])

    assert isinstance(result[0], pf.Signal)
    assert result[0].cshape == (2, 3)

    assert "Src_1" in result[1]
    assert "Rcv_2" in result[2]
    assert "foo" in result[1]
    assert "bar" in result[2]

    src_idx = result[1].index("Src_1")
    rec_idx = result[2].index("Rcv_2")

    sub_result: pf.Signal = result[0][src_idx, rec_idx]

    # separate the direct sound from the ground reflection
    toa_direct = 1.0 / 343.0  # time of arrival for the direct sound
    toa_reflection = 4.0 / 343.0  # time of arrival for the ground reflection
    sub_result = pf.dsp.time_window(
        sub_result,
        [(toa_reflection - toa_direct) / 2, toa_reflection - 1e-3],
        shape="right",
        unit="s",
    )  # type: ignore

    # Energy of the direct sound should be close to 1 as only air absorption should have an effect at 1m distance and a 1 in the IR is equivalent to 94dB at 1m distance
    assert pf.dsp.energy(sub_result) >= 0.95


def test_simulation_engine_run_simulation__run_path_failure(mocker):
    mock_run_path_simulation = mocker.patch("egret.simulation_engine.SimulationEngine._run_path_simulation")
    mock_run_path_simulation.return_value = None

    sim_engine = egret.SimulationEngine()

    with pytest.raises(FileNotFoundError, match="Propagation paths file not found"):
        sim_engine.run_simulation_as_signal(Path("non_existent.blend"))


def test_simulation_engine_directivity_database_passed_to_pelican(tmpdir):
    sim_config = egret.SimulationConfig()
    sim_config.directivity_database = Path(tmpdir)

    sim_engine = egret.SimulationEngine(config=sim_config)

    assert sim_engine.config.directivity_database == Path(sim_engine.config.pelican_config.directivity_db_search_path)  # type: ignore


def test_simulation_engine_material_database_no_override(tmpdir):
    path_1 = Path(tmpdir) / "directivities_1"
    path_2 = Path(tmpdir) / "directivities_2"
    path_1.mkdir(parents=True, exist_ok=True)
    path_2.mkdir(parents=True, exist_ok=True)

    sim_config = egret.SimulationConfig()
    sim_config.directivity_database = path_1
    sim_config.pelican_config.directivity_db_search_path = path_2  # type: ignore
    sim_engine = egret.SimulationEngine(config=sim_config)
    assert sim_engine.config.directivity_database != Path(sim_engine.config.pelican_config.directivity_db_search_path)  # type: ignore


def test_simulation_engine__encode_default():
    with pytest.raises(TypeError):
        egret.SimulationEngine._encode_default(object())


def test_simulation_engine__run_propagation_simulation_pelican_fail(mocker, tmpdir):
    mock_subprocess = mocker.patch("pelican.pelican_project.subprocess.run")
    mock_subprocess.return_value.stdout = b"Simulation completed successfully."
    mock_subprocess.return_value.stderr = b"Error during simulation."
    mock_subprocess.return_value.returncode = 1

    mock_longest_path = mocker.patch("egret.simulation_engine.SimulationEngine._determine_longest_path")
    mock_longest_path.return_value = 2.0

    working_dir = Path(tmpdir)
    sim_config = egret.SimulationConfig()
    sim_config.pelican_config = None
    sim_config.sampling_rate = 96000

    sim_engine = egret.SimulationEngine(config=sim_config, working_dir=working_dir)

    with pytest.raises(RuntimeError, match="Pelican failed with return code 1"):
        sim_engine._run_propagation_simulation(Path("foobar"))


def test_simulation_engine_convert_convert_dataset_to_signal():
    path_names = np.array(
        [
            [
                ["Path1", "Path2"],  # Source 1 to Receiver 1
                ["Path3", "Path4"],  # Source 1 to Receiver 2
            ],
            [
                ["Path5", "Path6"],  # Source 2 to Receiver 1
                ["Path7", "Path8"],  # Source 2 to Receiver 2
            ],
            [["", ""], ["", ""]],  # Source 3 to Receiver 1 (no paths)
        ]
    )
    ds = xr.Dataset(
        {
            "impulse_response": (["R", "S", "T"], np.random.rand(2, 3, 1024)),
            "sampling_rate": np.array([44100]),
            "source": np.array(["Source1", "Source2"]),
            "receiver": np.array(["Receiver1", "Receiver2"]),
            "path_names": (["S", "R", "P"], path_names),
        },
    )
    signal, source_names, receiver_names, path_names_res = egret.SimulationEngine.convert_dataset_to_signal(ds)
    assert isinstance(signal, pf.Signal)
    assert signal.cshape == (2, 3)
    assert source_names == ["Source1", "Source2"]
    assert receiver_names == ["Receiver1", "Receiver2"]
    np.testing.assert_array_equal(path_names_res, path_names)
