
"""Independent structural benchmark tests for Frame3D.

B1: Simply supported beam with a uniform distributed load.

This is a test-only assembly harness. It does not modify the
production solver or the existing Truss3D implementation.
"""

import numpy as np
import pytest

from core.frame3d import Frame3D


# ------------------------------------------------------------
# B1 benchmark properties (SI units)
# ------------------------------------------------------------

E = 200e9
G = E / (2.0 * (1.0 + 0.3))

A = 0.05
I = 8.0e-5
J = 1.0e-4

L_TOTAL = 6.0
W = 10000.0  # N/m, downward in global Z
EI = E * I


def solve_b1(number_of_elements):
    """Assemble and solve the simply supported B1 beam."""

    n = number_of_elements

    # Create equally spaced beam nodes.
    x_coordinates = np.linspace(0.0, L_TOTAL, n + 1)

    # Six global DOFs per node:
    # [ux, uy, uz, rx, ry, rz]
    total_dofs = 6 * (n + 1)

    K_global = np.zeros((total_dofs, total_dofs))
    F_global = np.zeros(total_dofs)

    elements = []

    # --------------------------------------------------------
    # Assemble element stiffness and consistent load vectors.
    # --------------------------------------------------------
    for i in range(n):
        start = (x_coordinates[i], 0.0, 0.0)
        end = (x_coordinates[i + 1], 0.0, 0.0)

        element = Frame3D(
            start_node_id=i + 1,
            end_node_id=i + 2,
            E=E,
            G=G,
            A=A,
            Iy=I,
            Iz=I,
            J=J,
            start_coords=start,
            end_coords=end,
        )

        elements.append(element)

        # Global DOF indices for the element.
        dofs = np.array(
            list(range(6 * i, 6 * i + 6))
            + list(range(6 * (i + 1), 6 * (i + 1) + 6))
        )

        # Assemble global stiffness.
        K_global[np.ix_(dofs, dofs)] += element.global_stiffness()

        # Apply downward uniform load in local -z.
        F_global[dofs] += element.global_equivalent_nodal_loads(
            q_z=-W
        )

    # --------------------------------------------------------
    # Boundary conditions from docs/BENCHMARKS.md.
    #
    # Left:  ux, uy, uz, rx restrained.
    # Right: uy, uz restrained.
    # --------------------------------------------------------
    fixed_dofs = {
        0, 1, 2, 3,
        6 * n + 1,
        6 * n + 2,
    }

    free_dofs = np.array(
        [i for i in range(total_dofs) if i not in fixed_dofs]
    )

    # Solve reduced stiffness equations.
    K_ff = K_global[np.ix_(free_dofs, free_dofs)]
    F_f = F_global[free_dofs]

    displacements = np.zeros(total_dofs)

    displacements[free_dofs] = np.linalg.solve(K_ff, F_f)

    # Recover support reactions.
    reactions = K_global @ displacements - F_global

    # --------------------------------------------------------
    # Recover the displacement and section actions at midspan.
    # --------------------------------------------------------
    x_mid = L_TOTAL / 2.0

    selected = None

    for i, element in enumerate(elements):
        x_start = x_coordinates[i]
        x_end = x_coordinates[i + 1]

        if x_start - 1e-12 <= x_mid <= x_end + 1e-12:
            selected = (i, element, x_start)
            break

    if selected is None:
        raise RuntimeError("Could not locate the beam midpoint.")

    i, middle_element, x_start = selected

    local_x = x_mid - x_start

    start_dofs = displacements[6 * i:6 * i + 6]
    end_dofs = displacements[
        6 * (i + 1):6 * (i + 1) + 6
    ]

    middle_displacement = middle_element.displacement_at(
        local_x,
        start_dofs,
        end_dofs,
        q_z=-W,
    )

    middle_actions = middle_element.station_actions(
        local_x,
        start_dofs,
        end_dofs,
        q_z=-W,
    )

    return {
        "displacements": displacements,
        "reactions": reactions,
        "middle_displacement": middle_displacement,
        "middle_actions": middle_actions,
        "K": K_global,
        "F": F_global,
    }


@pytest.mark.parametrize(
    "number_of_elements",
    [1, 2, 4, 8, 16],
)
def test_b1_simply_supported_beam(number_of_elements):
    """Verify the official B1 reference values for every mesh."""

    result = solve_b1(number_of_elements)

    u = result["displacements"]
    R = result["reactions"]

    mid = result["middle_displacement"]
    actions = result["middle_actions"]

    right_node = number_of_elements

    # --------------------------------------------------------
    # 1. Vertical support reactions.
    # --------------------------------------------------------
    left_reaction_z = R[2]
    right_reaction_z = R[6 * right_node + 2]

    assert left_reaction_z == pytest.approx(
        30000.0, rel=1e-6
    )

    assert right_reaction_z == pytest.approx(
        30000.0, rel=1e-6
    )

    # --------------------------------------------------------
    # 2. Midspan vertical displacement.
    # --------------------------------------------------------
    expected_deflection = -5.0 * W * L_TOTAL**4 / (
        384.0 * EI
    )

    assert mid[2] == pytest.approx(
        expected_deflection,
        rel=1e-6,
        abs=1e-9,
    )

    # --------------------------------------------------------
    # 3. Midspan bending moment.
    # --------------------------------------------------------
    expected_moment = W * L_TOTAL**2 / 8.0

    assert abs(actions["moment_y"]) == pytest.approx(
        expected_moment, rel=1e-6
    )

    # --------------------------------------------------------
    # 4. Midspan shear.
    # --------------------------------------------------------
    assert actions["shear_z"] == pytest.approx(
        0.0, abs=1e-6
    )

    # --------------------------------------------------------
    # 5. End rotations.
    #
    # For this horizontal beam, global Y rotation is local ry.
    # --------------------------------------------------------
    left_rotation = u[4]
    right_rotation = u[6 * right_node + 4]

    expected_rotation = W * L_TOTAL**3 / (
        24.0 * EI
    )

    assert abs(left_rotation) == pytest.approx(
        expected_rotation, rel=1e-6
    )

    assert abs(right_rotation) == pytest.approx(
        expected_rotation, rel=1e-6
    )

    # --------------------------------------------------------
    # 6. Global vertical equilibrium.
    # --------------------------------------------------------
    total_applied_z = np.sum(result["F"][2::6])
    total_reaction_z = (
        left_reaction_z + right_reaction_z
    )

    assert total_applied_z == pytest.approx(
        -W * L_TOTAL, rel=1e-12
    )

    assert total_reaction_z + total_applied_z == pytest.approx(
        0.0, abs=1e-6
    )


# ============================================================
# B2: CANTILEVER BENCHMARKS
# ============================================================

def solve_cantilever(load_vector):
    """Assemble and solve a one-element, fixed-root cantilever."""

    element = Frame3D(
        start_node_id=1,
        end_node_id=2,
        E=E,
        G=G,
        A=A,
        Iy=I,
        Iz=I,
        J=J,
        start_coords=(0.0, 0.0, 0.0),
        end_coords=(4.0, 0.0, 0.0),
    )

    K = element.global_stiffness()

    # Six DOFs at the fixed root and six at the free tip.
    fixed_dofs = np.arange(0, 6)
    free_dofs = np.arange(6, 12)

    # Solve the free degrees of freedom.
    K_ff = K[np.ix_(free_dofs, free_dofs)]
    F_f = load_vector[free_dofs]

    displacement = np.zeros(12)

    displacement[free_dofs] = np.linalg.solve(K_ff, F_f)

    # Recover support reactions.
    reactions = K @ displacement - load_vector

    return element, displacement, reactions


def test_b2a_cantilever_tip_load():
    """Verify a cantilever with a 20 kN downward tip load."""

    P = 20000.0  # N

    # Apply downward global Z force at the free tip.
    F = np.zeros(12)
    F[8] = -P

    element, u, reactions = solve_cantilever(F)

    L = 4.0

    # 1. Vertical support reaction.
    assert reactions[2] == pytest.approx(
        P, rel=1e-6
    )

    # 2. Fixed-root bending moment.
    assert abs(reactions[4]) == pytest.approx(
        P * L, rel=1e-6
    )

    # 3. Free-tip vertical displacement.
    expected_deflection = -P * L**3 / (3.0 * EI)

    assert u[8] == pytest.approx(
        expected_deflection,
        rel=1e-6,
        abs=1e-9,
    )

    # 4. Free-tip rotation about global Y.
    expected_rotation = P * L**2 / (2.0 * EI)

    assert abs(u[10]) == pytest.approx(
        expected_rotation, rel=1e-6
    )

    # 5. Global vertical equilibrium.
    assert reactions[2] + F[8] == pytest.approx(
        0.0, abs=1e-6
    )

    # 6. Root member end action agrees with the reaction.
    zero = np.zeros(6)

    fi, fj = element.member_end_forces(
        zero, u[6:12]
    )

    assert abs(fi[4]) == pytest.approx(
        P * L, rel=1e-6
    )


def test_b2b_cantilever_uniform_distributed_load():
    """Verify a cantilever with a 10 kN/m downward load."""

    w = 10000.0  # N/m, downward

    # Create the cantilever element.
    element = Frame3D(
        start_node_id=1,
        end_node_id=2,
        E=E,
        G=G,
        A=A,
        Iy=I,
        Iz=I,
        J=J,
        start_coords=(0.0, 0.0, 0.0),
        end_coords=(4.0, 0.0, 0.0),
    )

    L = 4.0

    # Build the consistent global distributed-load vector.
    F = element.global_equivalent_nodal_loads(q_z=-w)

    K = element.global_stiffness()

    fixed_dofs = np.arange(0, 6)
    free_dofs = np.arange(6, 12)

    K_ff = K[np.ix_(free_dofs, free_dofs)]
    F_f = F[free_dofs]

    displacement = np.zeros(12)

    displacement[free_dofs] = np.linalg.solve(K_ff, F_f)

    reactions = K @ displacement - F

    # 1. Vertical root reaction.
    expected_reaction = w * L

    assert reactions[2] == pytest.approx(
        expected_reaction, rel=1e-6
    )

    # 2. Fixed-root bending moment.
    expected_root_moment = w * L**2 / 2.0

    assert abs(reactions[4]) == pytest.approx(
        expected_root_moment, rel=1e-6
    )

    # 3. Free-tip vertical displacement.
    expected_deflection = -w * L**4 / (8.0 * EI)

    assert displacement[8] == pytest.approx(
        expected_deflection,
        rel=1e-6,
        abs=1e-9,
    )

    # 4. Free-tip rotation.
    expected_rotation = w * L**3 / (6.0 * EI)

    assert abs(displacement[10]) == pytest.approx(
        expected_rotation, rel=1e-6
    )

    # 5. Total distributed load.
    total_applied_z = float(np.sum(F[2::6]))

    assert total_applied_z == pytest.approx(
        -w * L, rel=1e-12
    )

    # 6. Global vertical equilibrium.
    assert reactions[2] + total_applied_z == pytest.approx(
        0.0, abs=1e-6
    )

    # 7. Root member end moment.
    zero = np.zeros(6)

    fi, fj = element.member_end_forces(
        zero,
        displacement[6:12],
        q_z=-w,
    )

    assert abs(fi[4]) == pytest.approx(
        expected_root_moment, rel=1e-6
    )


# ============================================================
# B3: PORTAL FRAME BENCHMARK
# ============================================================

def solve_b3_portal_frame():
    """Assemble and solve the three-member B3 portal frame."""

    # Node coordinates: global Z is vertical.
    coordinates = {
        "A": (0.0, 0.0, 0.0),
        "B": (0.0, 0.0, 4.0),
        "C": (6.0, 0.0, 4.0),
        "D": (6.0, 0.0, 0.0),
    }

    node_order = ["A", "B", "C", "D"]
    node_index = {
        name: index for index, name in enumerate(node_order)
    }

    # Member connectivity.
    connectivity = [
        ("A", "B"),
        ("B", "C"),
        ("D", "C"),
    ]

    total_dofs = 6 * len(node_order)

    K_global = np.zeros((total_dofs, total_dofs))
    F_global = np.zeros(total_dofs)

    elements = {}

    # Create and assemble the three frame members.
    for start_name, end_name in connectivity:
        element = Frame3D(
            start_node_id=node_index[start_name] + 1,
            end_node_id=node_index[end_name] + 1,
            E=E,
            G=G,
            A=A,
            Iy=I,
            Iz=I,
            J=J,
            start_coords=coordinates[start_name],
            end_coords=coordinates[end_name],
        )

        elements[(start_name, end_name)] = element

        start_index = node_index[start_name]
        end_index = node_index[end_name]

        dofs = np.array(
            list(range(6 * start_index, 6 * start_index + 6))
            + list(range(6 * end_index, 6 * end_index + 6))
        )

        K_global[np.ix_(dofs, dofs)] += element.global_stiffness()

    # Apply 20 kN horizontal load in global +X at joint B.
    F_global[6 * node_index["B"]] = 20000.0

    # Fully fixed supports at A and D.
    fixed_dofs = np.array(
        list(range(0, 6))
        + list(range(18, 24))
    )

    free_dofs = np.array(
        [i for i in range(total_dofs) if i not in fixed_dofs]
    )

    # Solve the reduced global stiffness equations.
    K_ff = K_global[np.ix_(free_dofs, free_dofs)]
    F_f = F_global[free_dofs]

    displacement = np.zeros(total_dofs)

    displacement[free_dofs] = np.linalg.solve(K_ff, F_f)

    # Recover all support reactions.
    reactions = K_global @ displacement - F_global

    # Recover local member end actions.
    member_actions = {}

    for (start_name, end_name), element in elements.items():
        start_index = node_index[start_name]
        end_index = node_index[end_name]

        u_start = displacement[
            6 * start_index:6 * start_index + 6
        ]

        u_end = displacement[
            6 * end_index:6 * end_index + 6
        ]

        fi, fj = element.member_end_forces(
            u_start, u_end
        )

        member_actions[(start_name, end_name)] = (fi, fj)

    return {
        "displacement": displacement,
        "reactions": reactions,
        "elements": elements,
        "member_actions": member_actions,
        "coordinates": coordinates,
        "K": K_global,
        "F": F_global,
    }


def test_b3_portal_frame():
    """Verify the official B3 portal-frame reference values."""

    result = solve_b3_portal_frame()

    u = result["displacement"]
    R = result["reactions"]

    actions = result["member_actions"]


    # --------------------------------------------------------
    # 1. Independent finite-axial 2D reference comparison.
    #
    # Source: tests/verify_b3_2d_reference.py
    # The 2D reference includes EA/L and EI stiffness.
    # --------------------------------------------------------

    reference = {
        "ux_B": 0.00533746976853,
        "uz_B": 0.00000213302996907,
        "ry_B": 0.00100141222590,

        "ux_C": 0.00533147213010,
        "uz_C": -0.00000213302996907,
        "ry_C": 0.000999725390088,

        "Fx_A": -10003.935950220,
        "Fz_A": -5332.574922678,
        "My_A": -24013.520804023,

        "Fx_D": -9996.064049780,
        "Fz_D": 5332.574922678,
        "My_D": -23991.029659911,
    }

    # Node B: global DOFs [ux, uy, uz, rx, ry, rz].
    assert u[6] == pytest.approx(
        reference["ux_B"], rel=1e-9, abs=1e-12
    )

    assert u[8] == pytest.approx(
        reference["uz_B"], rel=1e-9, abs=1e-12
    )

    assert u[10] == pytest.approx(
        reference["ry_B"], rel=1e-9, abs=1e-12
    )

    # Node C.
    assert u[12] == pytest.approx(
        reference["ux_C"], rel=1e-9, abs=1e-12
    )

    assert u[14] == pytest.approx(
        reference["uz_C"], rel=1e-9, abs=1e-12
    )

    assert u[16] == pytest.approx(
        reference["ry_C"], rel=1e-9, abs=1e-12
    )

    # A support reactions.
    assert R[0] == pytest.approx(
        reference["Fx_A"], rel=1e-9
    )
    assert R[2] == pytest.approx(
        reference["Fz_A"], rel=1e-9
    )
    assert R[4] == pytest.approx(
        reference["My_A"], rel=1e-9
    )

    # D support reactions.
    assert R[18] == pytest.approx(
        reference["Fx_D"], rel=1e-9
    )
    assert R[20] == pytest.approx(
        reference["Fz_D"], rel=1e-9
    )
    assert R[22] == pytest.approx(
        reference["My_D"], rel=1e-9
    )

    # --------------------------------------------------------
    # 5. Column base moments.
    #
    # Vertical columns:
    # local z corresponds to global Y.
    # --------------------------------------------------------
    fi_AB, fj_AB = actions[("A", "B")]
    fi_DC, fj_DC = actions[("D", "C")]

    assert abs(fi_AB[5]) == pytest.approx(
        24000.0, rel=1e-3
    )

    assert abs(fi_DC[5]) == pytest.approx(
        24000.0, rel=1e-3
    )

    # --------------------------------------------------------
    # 6. Column top moments.
    # --------------------------------------------------------
    assert abs(fj_AB[5]) == pytest.approx(
        16000.0, rel=1e-3
    )

    assert abs(fj_DC[5]) == pytest.approx(
        16000.0, rel=1e-3
    )

    # --------------------------------------------------------
    # 7. Beam end moments.
    #
    # For beam B-C:
    # local y corresponds to global Y.
    # --------------------------------------------------------
    fi_BC, fj_BC = actions[("B", "C")]

    assert abs(fi_BC[4]) == pytest.approx(
        16000.0, rel=1e-3
    )

    assert abs(fj_BC[4]) == pytest.approx(
        16000.0, rel=1e-3
    )

    # --------------------------------------------------------
    # 8. Beam shear magnitude.
    # --------------------------------------------------------
    assert abs(fi_BC[2]) == pytest.approx(
        5333.0, rel=1e-3
    )

    # --------------------------------------------------------
    # 9. Global force equilibrium.
    # --------------------------------------------------------
    total_fx = (
        R[0] + R[18] + result["F"][0] + result["F"][6]
    )

    total_fz = (
        R[2] + R[20] + np.sum(result["F"][2::6])
    )

    assert total_fx == pytest.approx(0.0, abs=1e-6)
    assert total_fz == pytest.approx(0.0, abs=1e-6)

    # --------------------------------------------------------
    # 10. Global moment equilibrium about point A, Y axis.
    # --------------------------------------------------------
    total_moment_y = 0.0

    for node_name, index in {
        "A": 0, "B": 1, "C": 2, "D": 3
    }.items():
        position = np.asarray(
            result["coordinates"][node_name], dtype=float
        )

        node_force = (
            R[6 * index:6 * index + 3]
            + result["F"][6 * index:6 * index + 3]
        )

        node_moment = (
            R[6 * index + 3:6 * index + 6]
            + result["F"][6 * index + 3:6 * index + 6]
        )

        total_moment = (
            np.cross(position, node_force) + node_moment
        )

        total_moment_y += total_moment[1]

    assert total_moment_y == pytest.approx(
        0.0, abs=1e-6
    )
