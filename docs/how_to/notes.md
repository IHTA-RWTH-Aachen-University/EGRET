# General notes

This pages collects some general notes about using the EGRET package that do not fit into the basic or advanced usage sections.

## Front direction

The "front" direction for the simulation in Blender (empty, arrows axis) is positive $y_{\text{blender}}$!
This makes sense as in OpenGL front is $-z_{\text{openGL}}$.
Transforming from Blender to OpenGL does exactly that:

$$ \begin{bmatrix} x_{\text{openGL}} \\ y_{\text{openGL}} \\ z_{\text{openGL}} \end{bmatrix} = \begin{bmatrix} 1 & 0 & 0 \\ 0 & 0 & 1 \\ 0 & -1 & 0 \end{bmatrix} \begin{bmatrix} x_{\text{blender}} \\ y_{\text{blender}} \\ z_{\text{blender}} \end{bmatrix} $$

## Free field

For a correct free field simulation you still need an object that is called "geometry".
This object then should have to vertices to create an empty scene for free field conditions.
If "geometry" does not exist, the whole scene is exported and the source and receiver meshes impact the simulation.

## Calibration

The impulse response results of EGRET can be considered calibrated.
A peak value of 0 dB (or 1 absolute) corresponds to no attenuation of the sound wave, i.e., the sound wave is not attenuated by the geometry and the distance between the source and receiver is 1 meter.
This means that if the source has a sound power of roughly 30 mW, the source will create a sound pressure of 1 Pa (94 dB) at a distance of 1 meter from the source.
As a result, the peak value of the impulse response will be 0 dB (or 1 absolute) if the source and receiver are 1 meter apart under free field conditions.
Accordingly, if the impulse response is used to create an auralization, when the input signal is calibrated to 94 dB SPL or plus/minus one (absolute), the resulting auralization will be calibrated to 94 dB SPL at a distance of 1 meter from the source.

Currently, the sound power of the source is not taken into account in the EGRET simulation pipeline, but this is planned for future versions.
For now, the sound power of the source can be applied to the impulse response after the simulation by multiplying the impulse response with the sound power factor:

$$ p_\text{factor} = \sqrt{\frac{P_\text{source} \cdot \rho_0 \cdot c}{4 \pi r^2}} $$

where $P_\text{source}$ is the sound power of the source, $\rho_0$ is the density of air, $c$ is the speed of sound and $r$ is the distance between the source and receiver.
Here, $r$ is the reference distance of 1 meter.

## Unplausibly high impulse response results

When you get unplausibly high impulse response results, e.g., with a peak of 1000 for a source with default sound power, this is likely due to an error in the propagation simulation of PELICAN.
This is a known issue.
The cause of this is that the underlying assumption of the diffraction model are violated.
This can happen if the distance between two interaction points between two edges is smaller than a quarter of the wavelength.
If this is the case, the diffraction model results in a very high diffraction coefficient, which leads to unplausibly high impulse response results.

One option to mitigate this issue is to enable the [`limit_to_one`](https://git.rwth-aachen.de/ita/ITAPropagationModels/-/blob/master/idl/ppe_config.webidl?ref_type=heads#L119){target="_blank"} in the PELICAN configuration of the [`diffraction_config`](../reference/egret/simulation_engine.md#egret.simulation_engine.PelicanConfig.diffraction_config).
