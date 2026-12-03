"""3D truss element (truss3d): axial stiffness only, 6 DOF per node.

Truss elements provide translational stiffness only; they do not provide
rotational stiffness.  Tensile forces are positive, compressive negative.

The element builds its 6x6 global stiffness from per-member E and A (SI).
A scalar uniform E/A is passed by the solver for the B4 and diagnostic
analyses; per-member E/A arrays are also accepted so that future
Section/Material resolution (A-D2) drops in without changing this module.
"""


from __future__ import annotations

import math

import numpy as np

from core.errors import AnalysisError


class Truss3D:
    """3D pin-jointed truss element between two nodes.

    Parameters
    ----------
    start_node : int
        Node id at the start of the member.
    end_node : int
        Node id at the end of the member.
    E : float
        Elastic modulus (Pa) for this member.
    A : float
        Cross-sectional area (m^2) for this member.
    start_coords : (float, float, float)
        (x, y, z) of the start node.
    end_coords : (float, float, float)
        (x, y, z) of the end node.
    """

    def __init__(self, start_node_id, end_node_id, E, A, start_coords, end_coords):
        self.start_node_id = int(start_node_id)
        self.end_node_id = int(end_node_id)
        self.E = float(E)
        self.A = float(A)
        self.start_coords = (float(start_coords[0]), float(start_coords[1]),
                             float(start_coords[2]))
        self.end_coords = (float(end_coords[0]), float(end_coords[1]),
                           float(end_coords[2]))

        self.length = math.sqrt(
            (self.end_coords[0] - self.start_coords[0]) ** 2
            + (self.end_coords[1] - self.start_coords[1]) ** 2
            + (self.end_coords[2] - self.start_coords[2]) ** 2
        )
        if self.length <= 0.0:
            raise AnalysisError(
                f"Zero-length member between nodes {start_node_id} and "
                f"{end_node_id}."
            )

        self.l = (self.end_coords[0] - self.start_coords[0]) / self.length
        self.m = (self.end_coords[1] - self.start_coords[1]) / self.length
        self.n = (self.end_coords[2] - self.start_coords[2]) / self.length

        # Direction cosines of the member axis (right-handed global frame).
        self.direction = np.array([self.l, self.m, self.n])

        self._k_global = self._build_global_stiffness()

    def _build_global_stiffness(self):
        """Assemble the 6x6 global stiffness matrix (N/m)."""
        ea_over_l = (self.E * self.A) / self.length
        l, m, n = self.l, self.m, self.n

        k = (ea_over_l * np.array([
            [l * l, l * m, l * n, -l * l, -l * m, -l * n],
            [l * m, m * m, m * n, -l * m, -m * m, -m * n],
            [l * n, m * n, n * n, -l * n, -m * n, -n * n],
            [-l * l, -l * m, -l * n, l * l, l * m, l * n],
            [-l * m, -m * m, -m * n, l * m, m * m, m * n],
            [-l * n, -m * n, -n * n, l * n, m * n, n * n],
        ]))
        return k

    def global_stiffness(self):
        """Return the 6x6 global stiffness matrix (N/m)."""
        return self._k_global

    def axial_force(self, u_start, u_end):
        """Axial force (N, tension positive) given nodal displacements.

        u_start, u_end : (3,) array-like, global displacements of the start
        and end nodes.
        """
        delta = np.asarray(u_end, dtype=float) - np.asarray(u_start, dtype=float)
        return (self.E * self.A / self.length) * float(np.dot(delta, self.direction))
