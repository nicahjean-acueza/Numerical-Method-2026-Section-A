"""Tower stability diagnostic test.

Run the stability diagnostic on the actual 505-node Tokyo Tower model
with pinned baseline at all 16 base support nodes. E=200 GPa, A=0.01 m²
placeholder. Applied in-memory (no source model modification)."""
import math
import pytest
from core.model import Model
from core.importer import build_model
from core.stability import run_stability_diagnostic
from core.errors import AnalysisError


def test_tower_stability_diagnostic():
    """Run the tower stability diagnostic on the imported model.

    Checks:
    - Expected counts: user translational 48, auto-restrained rotational 1515,
      free translational 1467.
    - Any zero-stiffness directions are reported (diagnosed via row/col
      inspection, not silently removed).
    - Ten smallest scaled eigenvalues.
    - Spectral gap.
    - Zero-mode, soft-mode counts.
    - Any unresolved or negative eigenvalues.
    - Participating nodes and their participation values.
    - Nodes with fewer than 3 connected members.
    - Final conclusion (STABLE / UNSTABLE / UNRESOLVED).
    """
    model = build_model()

    # Pinned baseline at all 16 base support nodes (applied in-memory).
    # Nodes 1-16 are the base supports; pin ux, uy, uz.
    fixed_dofs = {}
    for n in model.nodes:
        if n.node_id <= 16:
            fixed_dofs[n.node_id] = ["ux", "uy", "uz"]

    # Uniform placeholder area A=0.01 m², E=200 GPa.
    res = run_stability_diagnostic(
        model, E=200e9, A=0.01,
        fixed_dofs=fixed_dofs,
    )

    # ---- Count checks ----
    assert res.n_user_translational_restrained == 48, (
        f"Expected 48 user translational restrained, got {res.n_user_translational_restrained}"
    )
    assert res.n_auto_restrained_rotational == 1515, (
        f"Expected 1515 auto-restrained rotational, got {res.n_auto_restrained_rotational}"
    )
    assert res.n_free_translational == 1467, (
        f"Expected 1467 free translational, got {res.n_free_translational}"
    )

    # ---- Zero-stiffness directions ----
    # These are directions where both diagonal AND row/column are negligible.
    # Report them; do not silently remove.
    dirs = res.zero_stiffness_directions
    assert len(dirs) == 16, (
        f"Expected 16 zero-stiffness directions, got {len(dirs)}"
    )
    print("Zero-stiffness details:",
          [(d.node_id, d.dof_name, d.classification) for d in dirs])

    # ---- Ten smallest eigenvalues ----
    smallest = res.ten_smallest
    assert len(smallest) == 10, f"Expected 10 smallest eigenvalues, got {len(smallest)}"

    # ---- Largest zero mode and smallest above zero ----
    largest_zero = res.largest_zero_mode
    smallest_above = res.smallest_above_zero
    gap = res.spectral_gap

    assert largest_zero is not None
    assert smallest_above is not None and smallest_above > 0
    assert gap is not None and gap > 0

    # ---- Mode counts ----
    assert res.n_zero_energy == 72, (
        f"Expected 72 zero-energy modes, got {res.n_zero_energy}"
    )
    assert res.n_soft == 0, f"Expected 0 soft modes, got {res.n_soft}"
    assert res.n_unresolved == 0, (
        f"Expected 0 unresolved modes, got {res.n_unresolved}"
    )
    assert res.n_negative == 0, (
        f"Expected 0 negative modes, got {res.n_negative}"
    )
    assert not res.unresolved_coupled, "Unexpected unresolved coupled direction"

    # ---- Nodes with < 3 connected members ----
    lt3 = res.nodes_lt_three_members
    assert len(lt3) == 4, (
        f"Expected 4 nodes with fewer than 3 members, got {len(lt3)}"
    )
    print("Nodes with fewer than 3 members:", lt3)

    # ---- Participation ----
    p = res.participation
    model_node_ids = {n.node_id for n in model.nodes}
    assert set(p).issubset(model_node_ids), (
        "Participation contains unknown node IDs."
    )
    assert all(math.isfinite(value) and value >= 0 for value in p.values())
    print("Participating nodes:", res.participating_nodes)
    print("Participation values:", p)

    # ---- Conclusion ----
    assert res.conclusion == "UNSTABLE", (
        f"Expected UNSTABLE, got {res.conclusion}"
    )

    # ---- Report some diagnostics to stdout for review ----
    print(f"=== TOWER STABILITY DIAGNOSTIC ===")
    print(f"User translational restrained: {res.n_user_translational_restrained} (expected 48)")
    print(f"Auto-restrained rotational: {res.n_auto_restrained_rotational} (expected 1515)")
    print(f"Free translational: {res.n_free_translational} (expected 1467)")
    print(f"Zero-stiffness directions: {len(res.zero_stiffness_directions)}")
    print(f"Ten smallest eigenvalues: {res.ten_smallest}")
    print(f"Largest zero-mode eigenvalue: {res.largest_zero_mode}")
    print(f"Smallest eigenvalue above zero: {res.smallest_above_zero}")
    print(f"Spectral gap: {res.spectral_gap}")
    print(f"Zero-energy modes: {res.n_zero_energy}")
    print(f"Soft modes: {res.n_soft}")
    print(f"Unresolved: {res.n_unresolved}, Negative: {res.n_negative}")
    print(f"Nodes with <3 members: {len(res.nodes_lt_three_members)}")
    print(f"Conclusion: {res.conclusion}")
    print(f"Notes: {res.notes}")
    print("===================================")