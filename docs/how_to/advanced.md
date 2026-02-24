# Advanced usage

The advanced usage of the EGRET builds on the [basic usage](basic.md).
In this section we will cover some more advanced features, namely directivity and material properties.
Both of these features are defined in the Blender file.
Note, that directivities can also be defined in the python script.
The [`advanced_example.py`](../reference/egret/examples/advanced_example.md) can be used as additional reference for the advanced usage.

## Material properties

The material properties of the geometry can be defined in the Blender by creating a material and naming it according to the material specification.
As such, it is relatively easy to define which material is used for which face of the geometry.
The example scene also includes material specifications for the geometry, which can be used as a reference for how to set up the materials in Blender.

![Blender scene with materials](../assets/materials.png)

The image above shows how the materials can be defined in Blender.
After selecting the geometry, the materials tab can be opened (1) and materials can be created (2).
The name of the material must match the name of the material specification, e.g., "concrete" or "brick".
More on that later.
If a visualization is needed, the "Base Color" of the material can be changed to a different color (3).
For easier usage, the "Viewport Display" "Color" can also be changed (4).
In edit mode, the materials can then be assigned to the faces of the geometry, for this, please refer to Blender's documentation.

Next, the acoustic properties of the materials need to be defined.
For this, a material file needs to be created, which is a simple `ini` file that contains the material specifications.
Note, the file must have the file extension `.mat`.

The file should be structured as follows:

```ini
[Material]
name = brick
notes = Material generated from Allard-Champoux model with rho_0=1.204, c=343.0, sigma=10000000.0
absorp = # 31 values for the absorption coefficient at the 1/3 octave bands, starting at 20 Hz, separated by commas
scatter = # 31 values for the scattering coefficient at the 1/3 octave bands, starting at 20 Hz, separated by commas
impedancereal = # 31 values for the real part of the acoustic impedance at the 1/3 octave bands, starting at 20 Hz, separated by commas
impedanceimag = # 31 values for the imaginary part of the acoustic impedance at the 1/3 octave bands, starting at 20 Hz, separated by commas
```

Note, that the `name` field is used to link the material specification to the material in Blender, so it must match the name of the material in Blender.
The `absorp` field is used to define the absorption coefficient of the material, which is a value between 0 and 1 that defines how much sound is absorbed by the material.
If `impedancereal` and `impedanceimag` are defined, the absorption coefficient is ignored and the impedance is used for the simulation.
Currently, `scatter` is not used in the simulation, but it is included for completeness and future use.
Examples of material files can be found in the resources of the examples.

The material files can be collected in a folder, e.g., `materials`, and the path to this folder can be specified in the simulation configuration.

This brings us to the changes in the python script for the simulation.
First, the path to the material folder needs to be specified in the simulation configuration:

```python  hl_lines="6"
--8<-- "src/egret/examples/advanced_example.py:30:35"
```

Once the path to the material folder is specified, the materials are automatically loaded and used for the simulation.