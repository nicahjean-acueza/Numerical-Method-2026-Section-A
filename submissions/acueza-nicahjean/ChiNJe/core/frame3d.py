
"""3D Euler-Bernoulli frame element with 6 DOF per node.

Internal units:
    Force: N
    Length: m
    Stress: Pa
    Moment: N.m

Local DOF order:
    [ux, uy, uz, rx, ry, rz] at node i,
    followed by [ux, uy, uz, rx, ry, rz] at node j.

Coordinate conventions:
    Local x: from node i to node j.
    Local y and z: right-handed local transverse axes.
    R: columns are local axes expressed in global coordinates.
    Q: transforms global element displacements to local displacements.

    d_local = Q @ d_global
    K_global = Q.T @ K_local @ Q
    p_global = Q.T @ p_local

Distributed loads q_y and q_z are signed positive in their
respective local coordinate directions.
"""

from __future__ import annotations

import math

import numpy as np


class Frame3D:
    """Two-node 3D Euler-Bernoulli frame element.

    Parameters
    ----------
    start_node_id, end_node_id:
        Node identifiers.

    E:
        Young's modulus (Pa).

    G:
        Shear modulus (Pa).

    A:
        Cross-sectional area (m^2).

    Iy, Iz:
        Second moments of area (m^4).

    J:
        Torsional constant (m^4).

    start_coords, end_coords:
        Three-dimensional global coordinates (m).

    reference_vector:
        Optional vector used to establish the local transverse axes.
        If omitted, global Z is preferred, with global Y as fallback.
    """

    def __init__(
        self,
        start_node_id,
        end_node_id,
        E,
        G,
        A,
        Iy,
        Iz,
        J,
        start_coords,
        end_coords,
        reference_vector=None,
    ):
        self.start_node_id = int(start_node_id)
        self.end_node_id = int(end_node_id)

        # Validate and store material and section properties.
        properties = {
            "E": E,
            "G": G,
            "A": A,
            "Iy": Iy,
            "Iz": Iz,
            "J": J,
        }

        for name, value in properties.items():
            value = float(value)

            if not math.isfinite(value) or value <= 0.0:
                raise ValueError(
                    f"{name} must be a finite positive number."
                )

            setattr(self, name, value)

        # Validate global coordinates.
        self.start_coords = np.asarray(
            start_coords, dtype=float
        )
        self.end_coords = np.asarray(
            end_coords, dtype=float
        )

        if self.start_coords.shape != (3,):
            raise ValueError("start_coords must contain 3 values.")

        if self.end_coords.shape != (3,):
            raise ValueError("end_coords must contain 3 values.")

        if not np.all(np.isfinite(self.start_coords)):
            raise ValueError("Start coordinates must be finite.")

        if not np.all(np.isfinite(self.end_coords)):
            raise ValueError("End coordinates must be finite.")

        # Calculate the member length and local x-axis.
        delta = self.end_coords - self.start_coords
        self.length = float(np.linalg.norm(delta))

        if self.length <= 1e-12:
            raise ValueError(
                f"Zero-length frame member between nodes "
                f"{self.start_node_id} and {self.end_node_id}."
            )

        self.local_x = delta / self.length

        # Select a reference vector.
        if reference_vector is None:
            reference = np.array([0.0, 0.0, 1.0])

            # Avoid using global Z when the member is nearly vertical.
            if abs(np.dot(reference, self.local_x)) > 0.95:
                reference = np.array([0.0, 1.0, 0.0])
        else:
            reference = np.asarray(reference_vector, dtype=float)

            if reference.shape != (3,):
                raise ValueError(
                    "reference_vector must contain 3 values."
                )

            if not np.all(np.isfinite(reference)):
                raise ValueError(
                    "reference_vector must contain finite values."
                )

        reference_length = float(np.linalg.norm(reference))

        if reference_length <= 1e-12:
            raise ValueError("reference_vector cannot be zero.")

        reference = reference / reference_length

        # Construct the right-handed local coordinate system.
        local_y = np.cross(reference, self.local_x)
        local_y_length = float(np.linalg.norm(local_y))

        if local_y_length <= 1e-10:
            raise ValueError(
                "Reference vector is parallel to the member axis."
            )

        self.local_y = local_y / local_y_length
        self.local_z = np.cross(self.local_x, self.local_y)

        # Normalize the third axis to limit round-off error.
        self.local_z /= np.linalg.norm(self.local_z)

        # R columns are local unit axes expressed globally.
        self.R = np.column_stack(
            (self.local_x, self.local_y, self.local_z)
        )

        # Build the 12x12 displacement transformation matrix.
        # Each 3x3 block transforms global components to local.
        self.Q = np.zeros((12, 12), dtype=float)

        for start in (0, 3, 6, 9):
            self.Q[
                start:start + 3,
                start:start + 3
            ] = self.R.T

        # Precompute the local stiffness matrix.
        self.K_local = self._build_local_stiffness()

    def _build_local_stiffness(self):
        """Build the 12x12 local Euler-Bernoulli stiffness matrix."""

        L = self.length

        K = np.zeros((12, 12), dtype=float)

        # --------------------------------------------------
        # Axial stiffness: EA/L
        # --------------------------------------------------
        axial = self.E * self.A / L

        K[0, 0] = axial
        K[0, 6] = -axial
        K[6, 0] = -axial
        K[6, 6] = axial

        # --------------------------------------------------
        # Torsional stiffness: GJ/L
        # --------------------------------------------------
        torsion = self.G * self.J / L

        K[3, 3] = torsion
        K[3, 9] = -torsion
        K[9, 3] = -torsion
        K[9, 9] = torsion

        # --------------------------------------------------
        # Bending about local y.
        #
        # DOFs: [uz_i, ry_i, uz_j, ry_j]
        #
        # The ry rotation has the opposite sign to the
        # derivative of the local z displacement.
        # --------------------------------------------------
        bending_y = (self.E * self.Iy / L**3) * np.array(
            [
                [12, -6 * L, -12, -6 * L],
                [-6 * L, 4 * L**2, 6 * L, 2 * L**2],
                [-12, 6 * L, 12, 6 * L],
                [-6 * L, 2 * L**2, 6 * L, 4 * L**2],
            ],
            dtype=float,
        )

        dofs_y = [2, 4, 8, 10]
        K[np.ix_(dofs_y, dofs_y)] = bending_y

        # --------------------------------------------------
        # Bending about local z.
        #
        # DOFs: [uy_i, rz_i, uy_j, rz_j]
        # --------------------------------------------------
        bending_z = (self.E * self.Iz / L**3) * np.array(
            [
                [12, 6 * L, -12, 6 * L],
                [6 * L, 4 * L**2, -6 * L, 2 * L**2],
                [-12, -6 * L, 12, -6 * L],
                [6 * L, 2 * L**2, -6 * L, 4 * L**2],
            ],
            dtype=float,
        )

        dofs_z = [1, 5, 7, 11]
        K[np.ix_(dofs_z, dofs_z)] = bending_z

        # Enforce numerical symmetry.
        return 0.5 * (K + K.T)

    def local_stiffness(self):
        """Return a copy of the 12x12 local stiffness matrix."""
        return self.K_local.copy()

    def transformation_matrix(self):
        """Return a copy of the 12x12 transformation matrix."""
        return self.Q.copy()

    def global_stiffness(self):
        """Return the 12x12 stiffness matrix in global coordinates."""
        return self.Q.T @ self.K_local @ self.Q

    def _local_displacement_vector(
        self, u_global_start, u_global_end
    ):
        """Convert two global six-component nodal vectors to local."""

        u_start = np.asarray(u_global_start, dtype=float)
        u_end = np.asarray(u_global_end, dtype=float)

        if u_start.shape != (6,) or u_end.shape != (6,):
            raise ValueError(
                "Each nodal displacement vector must contain 6 DOFs."
            )

        if not np.all(np.isfinite(u_start)) or not np.all(
            np.isfinite(u_end)
        ):
            raise ValueError("Displacements must be finite.")

        u_global = np.concatenate((u_start, u_end))

        return self.Q @ u_global

    def local_equivalent_nodal_loads(
        self, q_y=0.0, q_z=0.0
    ):
        """Return consistent local nodal loads for uniform q_y and q_z.

        q_y is positive in local +y.
        q_z is positive in local +z.

        The returned vector has the same 12-DOF ordering as K_local.
        """

        q_y = float(q_y)
        q_z = float(q_z)

        if not math.isfinite(q_y) or not math.isfinite(q_z):
            raise ValueError("Distributed loads must be finite.")

        L = self.length
        loads = np.zeros(12, dtype=float)

        # Uniform load in local y.
        loads[[1, 5, 7, 11]] = [
            q_y * L / 2.0,
            q_y * L**2 / 12.0,
            q_y * L / 2.0,
            -q_y * L**2 / 12.0,
        ]

        # Uniform load in local z.
        loads[[2, 4, 8, 10]] = [
            q_z * L / 2.0,
            -q_z * L**2 / 12.0,
            q_z * L / 2.0,
            q_z * L**2 / 12.0,
        ]

        return loads

    def global_equivalent_nodal_loads(
        self, q_y=0.0, q_z=0.0
    ):
        """Transform consistent local loads into global coordinates."""

        p_local = self.local_equivalent_nodal_loads(q_y, q_z)

        return self.Q.T @ p_local

    def member_end_forces(
        self,
        u_global_start,
        u_global_end,
        q_y=0.0,
        q_z=0.0,
    ):
        """Recover local member end actions.

        Uses the convention:

            f_local = K_local @ d_local - p_local

        The returned tuple contains the six local actions at node i
        and the six local actions at node j.
        """

        d_local = self._local_displacement_vector(
            u_global_start, u_global_end
        )

        p_local = self.local_equivalent_nodal_loads(q_y, q_z)

        f_local = self.K_local @ d_local - p_local

        return f_local[:6].copy(), f_local[6:].copy()

    def displacement_at(
        self,
        x,
        u_global_start,
        u_global_end,
        q_y=0.0,
        q_z=0.0,
    ):
        """Interpolate local displacement [ux, uy, uz] at position x.

        Cubic Hermite interpolation is used for bending.

        Particular displacement terms account for a uniform
        distributed load on the member, assuming no shear
        deformation.
        """

        x = float(x)

        if not math.isfinite(x) or x < 0.0 or x > self.length:
            raise ValueError("Position x must lie between 0 and L.")

        q_y = float(q_y)
        q_z = float(q_z)

        if not math.isfinite(q_y) or not math.isfinite(q_z):
            raise ValueError("Distributed loads must be finite.")

        d = self._local_displacement_vector(
            u_global_start, u_global_end
        )

        L = self.length
        xi = x / L

        # Cubic Hermite shape functions.
        N1 = 1.0 - 3.0 * xi**2 + 2.0 * xi**3
        N2 = L * (xi - 2.0 * xi**2 + xi**3)
        N3 = 3.0 * xi**2 - 2.0 * xi**3
        N4 = L * (-xi**2 + xi**3)

        # Linear axial displacement.
        ux = (1.0 - xi) * d[0] + xi * d[6]

        # Local y displacement (bending about local z).
        uy = (
            N1 * d[1]
            + N2 * d[5]
            + N3 * d[7]
            + N4 * d[11]
        )

        # Particular displacement from uniform local-y load.
        uy += (
            q_y * x**2 * (L - x)**2
            / (24.0 * self.E * self.Iz)
        )

        # Local z displacement (bending about local y).
        uz = (
            N1 * d[2]
            - N2 * d[4]
            + N3 * d[8]
            - N4 * d[10]
        )

        # Particular displacement from uniform local-z load.
        uz += (
            q_z * x**2 * (L - x)**2
            / (24.0 * self.E * self.Iy)
        )

        return np.array([ux, uy, uz], dtype=float)

    def station_actions(
        self,
        x,
        u_global_start,
        u_global_end,
        q_y=0.0,
        q_z=0.0,
    ):
        """Recover signed local section actions at position x.

        Sign conventions:
            axial: positive tension
            shear_y: positive local-y section shear
            shear_z: positive local-z section shear
            moment_y: positive local-y moment
            moment_z: positive local-z moment

        These equations follow equilibrium from the left member end.
        Distributed loads use signed local-axis values.
        """

        x = float(x)

        if not math.isfinite(x) or x < 0.0 or x > self.length:
            raise ValueError("Position x must lie between 0 and L.")

        q_y = float(q_y)
        q_z = float(q_z)

        if not math.isfinite(q_y) or not math.isfinite(q_z):
            raise ValueError("Distributed loads must be finite.")

        f_i, _ = self.member_end_forces(
            u_global_start,
            u_global_end,
            q_y=q_y,
            q_z=q_z,
        )

        shear_y = f_i[1] + q_y * x
        moment_z = f_i[5] - f_i[1] * x - q_y * x**2 / 2.0

        shear_z = f_i[2] + q_z * x
        moment_y = f_i[4] + f_i[2] * x + q_z * x**2 / 2.0

        return {
            "axial": -float(f_i[0]),
            "shear_y": float(shear_y),
            "shear_z": float(shear_z),
            "torsion": -float(f_i[3]),
            "moment_y": float(moment_y),
            "moment_z": float(moment_z),
        }
