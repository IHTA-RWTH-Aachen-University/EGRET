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
