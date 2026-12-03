
"""Independent 2D direct-stiffness reference for portal benchmark B3.

This reference uses:
    - 3 DOF per node: ux, uz, rotation_y
    - Axial stiffness EA/L
    - Euler-Bernoulli bending stiffness EI
    - Exact member orientation transformations
    - Finite axial deformation

It does not use the Frame3D class to calculate the reference.
"""

import numpy as np


E = 200e9
A = 0.05
I = 8.0e-5

COORDINATES = {
    "A": (0.0, 0.0),
    "B": (0.0, 4.0),
    "C": (6.0, 4.0),
    "D": (6.0, 0.0),
}

MEMBERS = [
    ("A", "B"),
    ("B", "C"),
    ("D", "C"),
]

NODE_ORDER = ["A", "B", "C", "D"]


def element_2d_stiffness(start, end):
    """Return a conventional 2D frame element global stiffness."""

    dx = end[0] - start[0]
    dz = end[1] - start[1]

    L = float(np.hypot(dx, dz))
    c = dx / L
    s = dz / L

    # Local DOFs:
    # [u_i, v_i, theta_i, u_j, v_j, theta_j]
    K_local = np.zeros((6, 6))

    # Axial stiffness.
    axial = E * A / L

    K_local[np.ix_([0, 3], [0, 3])] = (
        axial * np.array([[1, -1], [-1, 1]])
    )

    # Bending stiffness.
    bending = E * I / L**3 * np.array([
        [12, -6 * L, -12, -6 * L],
        [-6 * L, 4 * L**2, 6 * L, 2 * L**2],
        [-12, 6 * L, 12, 6 * L],
        [-6 * L, 2 * L**2, 6 * L, 4 * L**2],
    ])

    bending_dofs = [1, 2, 4, 5]

    K_local[np.ix_(bending_dofs, bending_dofs)] = bending

    # Global-to-local displacement transformation.
    Q_node = np.array([
        [c, s, 0],
        [-s, c, 0],
        [0, 0, 1],
    ])

    Q = np.zeros((6, 6))
    Q[:3, :3] = Q_node
    Q[3:, 3:] = Q_node

    K_global = Q.T @ K_local @ Q

    return K_global


def solve_reference():
    """Assemble and solve the 2D portal frame."""

    total_dofs = 3 * len(NODE_ORDER)

    K = np.zeros((total_dofs, total_dofs))
    F = np.zeros(total_dofs)

    node_indices = {
        name: i for i, name in enumerate(NODE_ORDER)
    }

    for start_name, end_name in MEMBERS:

        kg = element_2d_stiffness(
            COORDINATES[start_name],
            COORDINATES[end_name],
        )

        i = node_indices[start_name]
        j = node_indices[end_name]

        dofs = (
            list(range(3 * i, 3 * i + 3))
            + list(range(3 * j, 3 * j + 3))
        )

        K[np.ix_(dofs, dofs)] += kg

    # 20 kN horizontal load at joint B.
    B_index = node_indices["B"]
    F[3 * B_index] = 20000.0

    # Fully fixed nodes A and D.
    A_index = node_indices["A"]
    D_index = node_indices["D"]

    fixed = (
        list(range(3 * A_index, 3 * A_index + 3))
        + list(range(3 * D_index, 3 * D_index + 3))
    )

    free = np.array([
        i for i in range(total_dofs) if i not in fixed
    ])

    u = np.zeros(total_dofs)

    u[free] = np.linalg.solve(
        K[np.ix_(free, free)],
        F[free],
    )

    reactions = K @ u - F

    return u, reactions, F


def main():
    u, reactions, loads = solve_reference()

    print("\n===== INDEPENDENT 2D B3 REFERENCE =====")
    print("Finite axial deformation: INCLUDED")
    print("Shear deformation: NEGLECTED")
    print("E:", E, "Pa")
    print("A:", A, "m2")
    print("I:", I, "m4")

    print("\n===== NODE DISPLACEMENTS =====")

    for i, name in enumerate(NODE_ORDER):
        d = u[3 * i:3 * i + 3]

        print(
            f"{name}: "
            f"ux={d[0]:.12g} m, "
            f"uz={d[1]:.12g} m, "
            f"rotation_y={d[2]:.12g} rad"
        )

    print("\n===== SUPPORT REACTIONS =====")

    for i, name in enumerate(NODE_ORDER):
        if name not in ("A", "D"):
            continue

        r = reactions[3 * i:3 * i + 3]

        print(
            f"{name}: "
            f"Fx={r[0] / 1000:.9f} kN, "
            f"Fz={r[1] / 1000:.9f} kN, "
            f"My={r[2] / 1000:.9f} kN.m"
        )

    print("\n===== EQUILIBRIUM CHECK =====")
    print("Sum Fx:", np.sum(reactions[0::3] + loads[0::3]), "N")
    print("Sum Fz:", np.sum(reactions[1::3] + loads[1::3]), "N")

    print("\nReference calculation completed.")


if __name__ == "__main__":
    main()
