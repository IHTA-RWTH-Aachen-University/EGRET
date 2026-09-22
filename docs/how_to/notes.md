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

This sound power factor can also be interpreted as a source gain that determines the level radiated by the source.

## Using directivities

The definition of directivities often varies between different software packages.
In EGRET, we recommend to use directivites that are normalized to the frontal direction.
For a directivity $D(\theta, \phi)$, derived from impulse response measurements on a spherical surface around a source, the normalization can be done as follows:

$$ D_\text{normalized}(\theta, \phi) = \frac{D(\theta, \phi)}{D(0, 0)} $$

where $D(0, 0)$ is the value of the directivity in the frontal direction.
Following the [_spherical elevation_](https://pyfar.readthedocs.io/en/stable/classes/pyfar.coordinates.html#coordinate-systems){target="_blank"} convention.
Do note, that this is a spectrum inversion and should ideally be regularized to avoid numerical issues, this is omitted here for simplicity.
The trumpet directivity used in the example is of this form, i.e., the directivity is normalized to the frontal direction.

As a result, the frontal direction will be an ideal Dirac impulse with a value of 1 (0 dB) and the other directions will be relative to the frontal direction.
This means that if the directivity is applied within the EGRET simulation pipeline, the resulting impulse response will contain only the influence of the spatial radiation, and __not__ the spectral shaping of the source.
This results in some advantages:

1. The directivity does not influence the calibration of the impulse response.
2. The directivity does not influence propagation delays resulting from the directivity measurement.
3. The spectral shaping of the source can be applied afterwards, e.g., by applying a filter to the impulse response or by utilizing a source signal that already contains the spectral shaping of the source.

Consider the following example:
You want to auralize a heat pump in a garden.
First, you measure the directivity of the heat pump in an anechoic chamber, which results in a directivity $D(\theta, \phi)$.
In the same measurements, you also record the sound, which you want to use as a source signal for the auralization.
Then, you normalize the directivity to the frontal direction, which results in $D_\text{normalized}(\theta, \phi)$.
With this normalized directivity, you can then run the EGRET simulation pipeline, which results in an impulse response that contains only the influence of the spatial radiation of the heat pump that has an ideal (flat) frequency response in the frontal direction.
Now you can convolve the impulse response with a source signal that already contains the spectral shaping of the heat pump, which results in an auralization that contains both the spatial radiation and the spectral shaping of the heat pump.

If you would have used an unnormalized directivity, the resulting impulse response would have contained both the influence of the spatial radiation and the spectral shaping of the heat pump.
When convolving this impulse response with the source signal, the resulting auralization would have contained the influence of the spectral shaping of the heat pump twice, which is not desired.

Another example could be a loudspeaker with which you want to auralize music.
Here, you can use the same approach as for the heat pump, but instead of using a source signal that already contains the spectral shaping of the loudspeaker, you use the music signal as the source signal.
This source signal does not contain the spectral shaping of the loudspeaker.
In this case, the source signal must be convolved with the front frequency response of the loudspeaker ($D(0, 0)$) which is the spectral shaping of the loudspeaker.
As a result, the auralization will contain both the spatial radiation and the spectral shaping of the loudspeaker, which is desired.

## Signal flow for an auralization

The following figure shows the signal flow for an auralization using EGRET.
It also highlights the influence of the [directivity](#using-directivities) and the [calibration](#calibration) on the auralization.

``` mermaid
graph LR
    subgraph EGRET
        C[(Directivity)] --> E[Sound power factor] --> F[Propagation]
    end
    A[Source signal] --> D[Spectral shaping] --> C
    B[Source signal with spectral shaping] --> C
    F --> G[Output auralization]

    C1@{ shape: braces, label: "Normalized to a maximum value of 1" }
    C2@{ shape: braces, label: "Normalized directivity" }
    C3@{ shape: braces, label: "Also interpreted as a source gain" }

    C1 -.-> A
    C1 -.-> B
    C1 -.-> D
    C2 -.-> C
    C3 -.-> E
```

## Unplausibly high impulse response results

When you get unplausibly high impulse response results, e.g., with a peak of 1000 for a source with default sound power, this is likely due to an error in the propagation simulation of PELICAN.
This is a known issue.
The cause of this is that the underlying assumption of the diffraction model are violated.
This can happen if the distance between two interaction points between two edges is smaller than a quarter of the wavelength.
If this is the case, the diffraction model results in a very high diffraction coefficient, which leads to unplausibly high impulse response results.

One option to mitigate this issue is to enable the [`limit_to_one`](https://ita.pages.rwth-aachen.de/ITAPropagationModels/api/config.html#pelican.pelican_config.HOUTDDiffractionConfig.limit_to_one){target="_blank"} in the PELICAN configuration of the [`diffraction_config`](../reference/egret/simulation_engine.md#egret.simulation_engine.SimulationConfig.pelican_config).
