# Basic GMSH

These are a set of basic scripts for generating test meshes in the GMSH 2.2
standard.

Each mesh generator is standalone and requires numpy and asteval.
`basic_gmsh.py` is a wrapper that imports the individual generators.

For more information on each script run `$ python <script> --help`.

For a second-order curved hex mesh (27-node hexes and 9-node boundary quads):

```sh
python cube_hex27_mesh.py -n 8 -l '2*pi' -0 0 -a 0.03
# Or, with the default amplitude:
python basic_gmsh.py -e hex27 -n 8 -l '2*pi'
```

This writes `cube_hex27_nx8.msh` in Gmsh 2.2 ASCII format. `-n` is the
number of elements per axis. Each coordinate receives the displacement
`a*l*sin(2*pi*(x-x0)/l)*sin(2*pi*(y-x0)/l)*sin(2*pi*(z-x0)/l)`, evaluated
at the original nodes. Normalization makes the deformation periodic in all
three directions for any cube size and origin. Boundary nodes stay fixed;
opposite faces retain the `periodic_0_l/r`, `periodic_1_l/r`, and
`periodic_2_l/r` physical names used by the linear meshes. Periodicity uses
these physical groups, as in the existing generators, without a `$Periodic`
section. The amplitude defaults to 0.03 and is limited to magnitude 0.05
to keep the deformation small; use zero for a straight quadratic mesh.
Very coarse grids can sample only zeros of the sine and show no curvature;
use at least three elements per axis.
