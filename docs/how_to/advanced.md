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
In edit mode, the materials can then be assigned to the faces of the geometry, for this, please refer to [Blender's documentation](https://docs.blender.org/manual/en/2.80/render/materials/assignment.html#edit-mode){target="_blank"}.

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
At the moment, there is no easy way to check if the materials are loaded correctly.
The best way is to check the `pelican.log` file, which is created in the current working directory after the simulation is finished.
In it, it is logged if a material is not found and the default material is used instead.

## Directivity

The directivity of the source can be defined in the Blender through a custom property of the source object or if the source is specified in the python script, the directivity can be defined there.
In this section we will cover how to define the directivity in Blender.

![Blender scene with directivity](../assets/directivity.png)

First, select the source object in Blender and go to the "Object Properties" tab (1).
Then, scroll down to the "Custom Properties" section and click on "New" (2).
The new property will be created with the name "prop" and a default value of 1.000.
To edit the property, click on the "Edit" button (3).
In the "Edit Property" window, the name of the property needs to be changed to "directivity" and the "Type" needs to be changed to "String" (4).
Click on "OK" to save the changes.
Now, the directivity can be defined in the "Value" field (5).
The string in the "Value" field needs to match the name of the directivity file that should be used for the simulation, e.g., "cardioid", "figure8" or in the example "trumpet_norm".
Note, that the file extension of the directivity file is not needed in the "Value" field.
Currently only `SOFA` files are supported for the directivity.
This concludes the Blender part for defining the directivity.

Now in the python script, similar to the materials, the path to the directivity files needs to be specified in the simulation configuration:

```python  hl_lines="7"
--8<-- "src/egret/examples/advanced_example.py:30:36"
```

In the specified folder, the directivity files need to be stored, e.g., `cardioid.sofa`, `figure8.sofa` and `trumpet_norm.sofa`.
Once the path to the directivity files is specified, the directivity is automatically loaded and used for the simulation.

## Ambisonics

EGRET is able to simulate ambisonic receivers with PELICAN versions 1.1.0 and higher.
To use this feature, the [`PelicanConfig.receiver_config`](../reference/egret/simulation_engine.md#egret.simulation_engine.PelicanConfig.receiver_config) needs to be adapted.
Instead of the "`PassthroughConfig`", the "`AmbisonicsConfig`" needs to be used, which has the following parameters:

- `order`: The order of the ambisonic receiver, which defines the number of channels in the output. The number of channels is given by $(\text{order} + 1)^2$. The channel ordering is ACN[^1].
- `normalization`: The normalization scheme for the ambisonic receiver, which can be either "SN3D"[^1] or "N3D"[^1]. The default is "SN3D"[^1].

In the python script, this could be defined as follows.
In the configuration, not specified parameters are set to their default values.
For example, the normalization is set to "SN3D"[^1] by default.

```python  hl_lines="6-9"
config = SimulationConfig()
config.reflection_order = 2
config.diffraction_order = 2
config.combined_order = 2

config.pelican_config.receiver_config = {  # type: ignore
    "type": "AmbisonicsConfig",
    "order": 2,
}
```

For a full example of how to use the ambisonic receiver, please refer to the [example](../reference/egret/examples/hoa_example.md) in the examples section of the documentation.

## Separate paths

EGRET is able to output the separate paths that are calculated in the simulation.
The example [`sep_path_example.py`](../reference/egret/examples/sep_path_example.md) can be used as a reference for how to use this feature.
This can be useful for debugging purposes, e.g., to check if the paths that are calculated in the simulation are correct or if result of the simulation should be adapted after the path calculation.
For example, if the reflection order should be limited after the path calculation, the separate paths can be filtered to only include paths with a reflection order of 1 or 2, and then the final impulse response can be calculated with the filtered paths.

[^1]: [`https://en.wikipedia.org/wiki/Ambisonic_data_exchange_formats`](https://en.wikipedia.org/wiki/Ambisonic_data_exchange_formats){target="_blank"}
