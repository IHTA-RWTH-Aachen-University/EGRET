# Basic usage

This section provides a basic tutorial for using the EGRET package, including how to set up a simple simulation and run it.
In the simples case, only two files are needed: a Blender file containing the geometry, source, and receiver meshes, and a small python script to run the simulation.
The [`basic_example`](../reference/egret/examples/basic_example.md) shows the basic usage.
To begin, we will go through the steps of creating a suitable Blender file and then running the simulation with the python script.

Note, the example runner script [`egret-examples`](../index.md#running-examples) has the options to open the example script folder as well as to open the example Blender file, which can be useful for quickly starting with the examples.

Let's start with the Blender file.
In the Blender file, we need to create the geometry of the scene, the source and receiver.
The connection between the objects in Blender and the simulation is done through the names of the objects.
As such, the objects in Blender need to be named according to the convention used in the EGRET package.
For the geometry, a mesh object named __"Geometry"__ is needed.
This is case-insensitive, and "geometry" can also be part of a longer name, e.g., "my_geometry".
For the source, an object that contains __"source", "src" or "emitter"__ is needed, e.g., "my_src" or "emitter_001".
For the receiver, an object that contains __"receiver", "rcv" or "sensor"__ is needed, e.g., "receiver_001" or "my_sensor".
The geometry can be any mesh object, e.g., a cube or a more complex geometry.
The source and receiver can be any object, e.g., an empty or a mesh object, since the source and receiver meshes are not used for the simulation, we recommend using empties for the source and receiver but using mesh can be useful for visualization purposes.
The empty object "Arrows" can be especially useful as it shows the orientation of the source and receiver (see the [notes](notes.md#front-direction) for more details on the orientation).
For the simulation, only the location and rotation of the source and receiver are used.
It is also possible to have multiple sources and receivers in the Blender file, as long as they are named according to the convention.

The final scene could look like this:

![Blender scene with geometry, source, and receiver](../assets/blender_scene.png)

This is the Blender file that is used for the basic example, which can be found in the [examples](../reference/egret/examples/index.md) section of the documentation.
For the simulation it is also important that the normals of the geometry are setup correctly and point "into" the scene.
For indoor environments "into" the scene means towards the inside of the room.
In urban environments this is a bit more complex and "into" the scene could mean towards the of the street.
In Blender this can be checked by going into edit mode with the geometry selected and enabling the normals in the viewport overlay.
The following image shows how this looks like for the basic example.
If the normals are not setup correctly, they can be [recalculated or flipped](https://docs.blender.org/manual/en/2.81/modeling/meshes/editing/normals.html#tools){target="_blank"}.

![Blender scene with normals enabled](../assets/blender_normals.png)

Another important aspect of the geometry is that it should be a single mesh object, i.e., it should not be made up of multiple objects.
Furthermore, the geometry should also be a single connected mesh, i.e., it should not be made up of multiple disconnected parts.
This can be checked in edit mode by first deselecting all vertices and then selecting linked vertices with the shortcut "L".
If all vertices are selected, the geometry is a single connected mesh.
The last aspect is not strictly necessary, but it is recommended to have a single connected mesh for the geometry as it can lead to faster simulations and, more importantly, if all geometry is connected, diffraction paths can be correctly identified and simulated.

Now for the python script!
First, we need to import the necessary modules: (Matplotlib is only needed for plotting the results and can be omitted if not needed.)

```python
import pyfar as pf
from pathlib import Path
from egret.simulation_engine import SimulationConfig, SimulationEngine
import matplotlib.pyplot as plt
```

Now we create a configuration for the simulation.
In the example below, the diffraction, reflection and combined order are specified.
The combined order is the maximum order of interactions that are considered in the simulation.
As such in this example no paths with a combination of diffraction and reflection are considered.
For the full list of configuration options, see the [API documentation](../reference/egret/simulation_engine.md#egret.simulation_engine.SimulationConfig).

```python
--8<-- "src/egret/examples/basic_example.py:31:34"
```

Next, the simulation engine needs to be created with the config and a working directory for the simulation.
In the working directory, the simulation files are created and the simulation is run.

```python
--8<-- "src/egret/examples/basic_example.py:36:37"
```

With the simulation engine created, the simulation can be run.
For this two options are available: [`run_simulation_as_signal`](../reference/egret/simulation_engine.md#egret.simulation_engine.SimulationEngine.run_simulation_as_signal) and [`run_simulation_as_dataset`](../reference/egret/simulation_engine.md#egret.simulation_engine.SimulationEngine.run_simulation_as_dataset).
The first option runs the simulation and returns the results as a `pyfar.Signal` object, while the second option returns the simulation as an `xarray.Dataset` object containing the results.
For the basic usage, the first option is sufficient.
The second option can be useful if more control over the result is needed as the `xarray.Dataset` stores the impulse responses and metadata in a structured way.
It is also possible to define source and receivers through the API instead of using a Blender file, but defining the source and receiver in Blender is more intuitive and avoids errors due to the coordinate system transformation between Blender and OpenGL.

```python
--8<-- "src/egret/examples/basic_example.py:39:41"
```

Lastly, we can plot and save the results of the simulation using the [`pyfar` functions](http://pyfar.org){target="_blank"}.

```python
--8<-- "src/egret/examples/basic_example.py:43:50"
```
