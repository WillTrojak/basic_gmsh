import argparse

from asteval import Interpreter
import numpy as np


def math_expr(s):
    aeval = Interpreter()
    result = aeval(s)
    if aeval.error:
        raise argparse.ArgumentTypeError(f'{s!r}: {aeval.error_msg}')
    return float(result)


def gmsh_header():
    return '''
$MeshFormat
2.2 0 8
$EndMeshFormat
$PhysicalNames
7
3 1 "fluid"
2 2 "periodic_0_l"
2 3 "periodic_1_l"
2 4 "periodic_2_l"
2 5 "periodic_0_r"
2 6 "periodic_1_r"
2 7 "periodic_2_r"
$EndPhysicalNames
'''


def gmsh_nodes(points):
    lines = ['$Nodes', str(len(points))]
    for i, point in enumerate(points, 1):
        lines.append(f'{i} ' + ' '.join(map(str, point)))
    lines.append('$EndNodes')
    return '\n'.join(lines) + '\n'


def grid_index(nx, ny, i, j, k):
    return k*nx*ny + j*nx + i + 1


# Gmsh Hexahedron27 order, on a 3 x 3 x 3 reference grid.
HEX27 = np.array([
    (0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0),
    (0, 0, 2), (2, 0, 2), (2, 2, 2), (0, 2, 2),
    (1, 0, 0), (0, 1, 0), (0, 0, 1), (2, 1, 0),
    (2, 0, 1), (1, 2, 0), (2, 2, 1), (0, 2, 1),
    (1, 0, 2), (0, 1, 2), (2, 1, 2), (1, 2, 2),
    (1, 1, 0), (1, 0, 1), (0, 1, 1), (2, 1, 1),
    (1, 2, 1), (1, 1, 2), (1, 1, 1),
])
QUAD9 = np.array([
    (0, 0), (2, 0), (2, 2), (0, 2),
    (1, 0), (2, 1), (1, 2), (0, 1), (1, 1),
])


def make_mesh(l, x0, nx, amplitude=0.03):
    """Generate a curved cube; nx is the number of corner nodes per axis."""
    if not isinstance(nx, (int, np.integer)) or nx < 2:
        raise ValueError('nx must be an integer of at least 2')
    if not np.isfinite(l) or l <= 0 or not np.isfinite(x0):
        raise ValueError('l must be positive and l and x0 must be finite')
    if not np.isfinite(amplitude) or abs(amplitude) > 0.05:
        raise ValueError('amplitude must be finite and between -0.05 and 0.05')

    n = 2*nx - 1
    r = np.linspace(0, 1, n)
    z, y, x = np.meshgrid(r, r, r, indexing='ij')
    reference = np.column_stack((x.ravel(), y.ravel(), z.ravel()))
    waves = np.sin(2*np.pi*reference)
    # Force exact zero displacement on the boundary, including sin(2*pi).
    waves[(reference == 0) | (reference == 1)] = 0
    displacement = amplitude*l*np.prod(waves, axis=1)
    points = x0 + l*reference + displacement[:, None]

    lines = []

    def element(kind, tag, indices):
        nodes = [grid_index(n, n, *ijk) for ijk in indices]
        lines.append(f'{len(lines) + 1} {kind} 2 {tag} {tag} '
                     + ' '.join(map(str, nodes)))

    for axis in range(3):
        tangents = [d for d in range(3) if d != axis]
        for side in range(2):
            for j in range(nx - 1):
                for i in range(nx - 1):
                    indices = np.zeros((9, 3), dtype=int)
                    indices[:, axis] = side*(n - 1)
                    indices[:, tangents] = QUAD9 + (2*i, 2*j)
                    element(10, 2 + axis + 3*side, indices)

    for k in range(nx - 1):
        for j in range(nx - 1):
            for i in range(nx - 1):
                element(12, 1, HEX27 + (2*i, 2*j, 2*k))

    elements = (f'$Elements\n{len(lines)}\n' + '\n'.join(lines)
                + '\n$EndElements\n')
    return gmsh_header() + gmsh_nodes(points) + elements


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Make a curved Hexahedron27 cube')
    parser.add_argument('-n', '--nx', required=True, type=int,
                        help='number of elements per axis')
    parser.add_argument('-l', default=1, type=math_expr)
    parser.add_argument('-0', '--x0', default=0, type=float)
    parser.add_argument('-a', '--amplitude', default=0.03, type=float,
                        help='displacement as a fraction of l (default: 0.03; |a| <= 0.05)')
    args = parser.parse_args()
    try:
        msh = make_mesh(args.l, args.x0, args.nx + 1, args.amplitude)
    except ValueError as exc:
        parser.error(str(exc))
    with open(f'cube_hex27_nx{args.nx}.msh', 'w') as f:
        f.write(msh)
