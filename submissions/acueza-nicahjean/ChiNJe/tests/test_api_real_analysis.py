import pytest

from core.api import analyze, analyze_with_loads
from core.errors import AnalysisError
from core.importer import build_model
from core.model import (
    Model,
    Node,
    Member,
    Support,
    Section,
    Material,
)


def _configured_b4_model():
    """Build a small, explicitly configured tripod benchmark."""

    return Model(
        name="API B4 benchmark",
        nodes=[
            Node(1, 3.0, 0.0, 0.0),
            Node(2, -1.5, 2.598076, 0.0),
            Node(3, -1.5, -2.598076, 0.0),
            Node(4, 0.0, 0.0, 4.0),
        ],
        members=[
            Member(1, 1, 4, "MAIN_LEG"),
            Member(2, 2, 4, "MAIN_LEG"),
            Member(3, 3, 4, "MAIN_LEG"),
        ],
        supports=[
            Support(1, "PINNED", "BENCHMARK_SUPPORT"),
            Support(2, "PINNED", "BENCHMARK_SUPPORT"),
            Support(3, "PINNED", "BENCHMARK_SUPPORT"),
        ],
        metadata={
            "classification": "CONTROLLED_BENCHMARK_MODEL",
            "analysis_readiness": "READY_FOR_LINEAR_STATIC",
            "analysis_config": {
                "section_area_source": "PROVISIONAL_GROUP_RATIOS",
                "E": 200e9,
                "density": 7850.0,
                "gravity": 9.815,
                "poisson_ratio": 0.30,
                "fixed_dofs": {
                    1: ["ux", "uy", "uz"],
                    2: ["ux", "uy", "uz"],
                    3: ["ux", "uy", "uz"],
                },
            },
        },
    )


def test_real_api_runs_configured_b4_benchmark():
    model = _configured_b4_model()

    results = analyze(
        model,
        case_id="LC1",
        options={"A0": 0.002},
    )

    assert results.is_mock is False
    assert results.case_id == "LC1"
    assert results.solver_used != "MOCK"

    assert set(results.nodes) == {1, 2, 3, 4}
    assert set(results.members) == {1, 2, 3}

    assert results.nodes[4].uz < 0.0

    assert results.member_types == {
        1: "truss3d",
        2: "truss3d",
        3: "truss3d",
    }

    assert results.auto_restrained_dofs

    assert {1, 2, 3}.issubset(set(results.reactions))

    assert results.total_member_weight > 0.0
    assert results.total_applied_gravity > 0.0
    assert results.load_check_error == pytest.approx(0.0, abs=1e-12)

    assert results.equilibrium_error < 1e-10

    assert results.options_used["A0"] == pytest.approx(0.002)

    assert any(
        "PROVISIONAL INPUT" in warning
        for warning in results.warnings
    )


def test_real_api_rejects_model_without_readiness_configuration():
    model = _configured_b4_model()
    model.metadata.pop("analysis_readiness")

    with pytest.raises(AnalysisError, match="not explicitly marked"):
        analyze(model)


def test_real_api_rejects_tower_not_analysis_ready_even_if_flag_is_added():
    model = build_model()

    # Test the guard without modifying the original source metadata.
    model.metadata["analysis_readiness"] = "READY_FOR_LINEAR_STATIC"

    model.metadata["analysis_config"] = {
        "section_area_source": "PROVISIONAL_GROUP_RATIOS",
        "E": 200e9,
        "density": 7850.0,
        "gravity": 9.815,
        "poisson_ratio": 0.30,
        "fixed_dofs": {
            node_id: ["ux", "uy", "uz"]
            for node_id in range(1, 17)
        },
    }

    with pytest.raises(AnalysisError, match="not analysis-ready"):
        analyze(model)


def test_real_api_rejects_unresolved_support_restraint():
    model = _configured_b4_model()
    model.supports[0].restraint = "TBD"

    with pytest.raises(AnalysisError, match="unresolved restraint"):
        analyze(model)


def test_real_api_rejects_assigned_section_not_yet_consumed():
    model = _configured_b4_model()
    model.members[0].section_id = "SECTION-001"

    with pytest.raises(AnalysisError, match="does not yet consume assigned section"):
        analyze(model)


def test_real_api_rejects_missing_frame_properties():
    model = _configured_b4_model()

    model.metadata["analysis_config"]["member_types"] = {
        1: "frame3d",
    }

    with pytest.raises(AnalysisError, match="analysis_config\\['G'\\]"):
        analyze(model)

def _configured_b4_assigned_model():
    """B4 benchmark with two different assigned material/section sets."""

    model = _configured_b4_model()

    model.sections = [
        Section(
            section_id="S1",
            description="Synthetic benchmark section 1",
            area=0.002,
        ),
        Section(
            section_id="S2",
            description="Synthetic benchmark section 2",
            area=0.004,
        ),
    ]

    model.materials = [
        Material(
            material_id="M1",
            description="Synthetic benchmark steel 1",
            elastic_modulus=200e9,
            poissons_ratio=0.30,
            density=7850.0,
        ),
        Material(
            material_id="M2",
            description="Synthetic benchmark steel 2",
            elastic_modulus=190e9,
            poissons_ratio=0.28,
            density=7700.0,
        ),
    ]

    assignments = [
        ("S1", "M1"),
        ("S2", "M2"),
        ("S1", "M1"),
    ]

    for member, (section_id, material_id) in zip(
        model.members,
        assignments,
    ):
        member.section_id = section_id
        member.material_id = material_id

    model.metadata["analysis_config"] = {
        "section_area_source": "ASSIGNED_SECTIONS",
        "gravity": 9.815,
        "fixed_dofs": {
            1: ["ux", "uy", "uz"],
            2: ["ux", "uy", "uz"],
            3: ["ux", "uy", "uz"],
        },
    }

    return model


def _configured_assigned_frame_cantilever():
    """One fully fixed frame member with explicit section properties."""

    return Model(
        name="Assigned frame cantilever benchmark",
        nodes=[
            Node(1, 0.0, 0.0, 0.0),
            Node(2, 4.0, 0.0, 0.0),
        ],
        members=[
            Member(
                1,
                1,
                2,
                "TEST_FRAME",
                "FRAME_S1",
                "STEEL_M1",
            ),
        ],
        sections=[
            Section(
                section_id="FRAME_S1",
                description="Synthetic frame section",
                area=0.01,
                moment_of_inertia_y=8.0e-5,
                moment_of_inertia_z=5.0e-5,
                torsional_constant=1.0e-4,
            ),
        ],
        materials=[
            Material(
                material_id="STEEL_M1",
                description="Synthetic frame material",
                elastic_modulus=200e9,
                poissons_ratio=0.30,
                density=7850.0,
            ),
        ],
        supports=[
            Support(
                1,
                "FIXED",
                "BENCHMARK_SUPPORT",
            ),
        ],
        metadata={
            "classification": "CONTROLLED_FRAME_BENCHMARK",
            "analysis_readiness": "READY_FOR_LINEAR_STATIC",
            "analysis_config": {
                "section_area_source": "ASSIGNED_SECTIONS",
                "gravity": 9.815,
                "member_types": {
                    1: "frame3d",
                },
                "fixed_dofs": {
                    1: [
                        "ux",
                        "uy",
                        "uz",
                        "rx",
                        "ry",
                        "rz",
                    ],
                },
            },
        },
    )


def _configured_b1_beam(number_of_elements=4):
    """Build the assigned-property B1 simply supported beam."""

    from core.frame3d import Frame3D

    span = 6.0
    E = 200e9
    A = 0.05
    I = 8.0e-5
    J = 1.0e-4

    nodes = []
    members = []

    # Create equally spaced nodes along global X.
    for i in range(number_of_elements + 1):
        x = span * i / number_of_elements
        nodes.append(Node(i + 1, x, 0.0, 0.0))

    # Create frame members between consecutive nodes.
    for i in range(number_of_elements):
        members.append(
            Member(
                i + 1,
                i + 1,
                i + 2,
                "B1_BEAM",
                "B1_SECTION",
                "B1_MATERIAL",
            )
        )

    # Left support: ux, uy, uz, rx.
    # Right support: uy, uz.
    fixed_dofs = {
        1: ["ux", "uy", "uz", "rx"],
        number_of_elements + 1: ["uy", "uz"],
    }

    return Model(
        name="B1 Simply Supported Beam API Benchmark",
        nodes=nodes,
        members=members,
        sections=[
            Section(
                section_id="B1_SECTION",
                description="B1 benchmark section",
                area=A,
                moment_of_inertia_y=I,
                moment_of_inertia_z=I,
                torsional_constant=J,
            ),
        ],
        materials=[
            Material(
                material_id="B1_MATERIAL",
                description="B1 benchmark material",
                elastic_modulus=E,
                poissons_ratio=0.30,
                density=7850.0,
            ),
        ],
        supports=[
            Support(1, "CUSTOM", "B1_LEFT_SUPPORT"),
            Support(
                number_of_elements + 1,
                "CUSTOM",
                "B1_RIGHT_SUPPORT",
            ),
        ],
        metadata={
            "classification": "CONTROLLED_FRAME_BENCHMARK",
            "analysis_readiness": "READY_FOR_LINEAR_STATIC",
            "analysis_config": {
                "section_area_source": "ASSIGNED_SECTIONS",
                "gravity": 9.815,
                "member_types": {
                    i + 1: "frame3d"
                    for i in range(number_of_elements)
                },
                "fixed_dofs": fixed_dofs,
            },
        },
    )



def _configured_b3_portal_frame():
    """Build the assigned-property B3 portal-frame benchmark."""

    E = 200e9
    I = 8.0e-5
    A = 0.05
    J = 1.0e-4

    return Model(
        name="B3 Portal Frame API Benchmark",
        nodes=[
            Node(1, 0.0, 0.0, 0.0),  # A
            Node(2, 0.0, 0.0, 4.0),  # B
            Node(3, 6.0, 0.0, 4.0),  # C
            Node(4, 6.0, 0.0, 0.0),  # D
        ],
        members=[
            Member(
                1, 1, 2,
                "B3_FRAME",
                "B3_SECTION",
                "B3_MATERIAL",
            ),
            Member(
                2, 2, 3,
                "B3_FRAME",
                "B3_SECTION",
                "B3_MATERIAL",
            ),
            Member(
                3, 4, 3,
                "B3_FRAME",
                "B3_SECTION",
                "B3_MATERIAL",
            ),
        ],
        sections=[
            Section(
                section_id="B3_SECTION",
                description="B3 benchmark section",
                area=A,
                moment_of_inertia_y=I,
                moment_of_inertia_z=I,
                torsional_constant=J,
            ),
        ],
        materials=[
            Material(
                material_id="B3_MATERIAL",
                description="B3 benchmark material",
                elastic_modulus=E,
                poissons_ratio=0.30,
                density=7850.0,
            ),
        ],
        supports=[
            Support(1, "FIXED", "B3_LEFT_BASE"),
            Support(4, "FIXED", "B3_RIGHT_BASE"),
        ],
        metadata={
            "classification": "CONTROLLED_FRAME_BENCHMARK",
            "analysis_readiness": "READY_FOR_LINEAR_STATIC",
            "analysis_config": {
                "section_area_source": "ASSIGNED_SECTIONS",
                "gravity": 9.815,
                "member_types": {
                    1: "frame3d",
                    2: "frame3d",
                    3: "frame3d",
                },
                "fixed_dofs": {
                    1: ["ux", "uy", "uz", "rx", "ry", "rz"],
                    4: ["ux", "uy", "uz", "rx", "ry", "rz"],
                },
            },
        },
    )


def test_real_api_uses_individual_assigned_section_and_material_properties():
    model = _configured_b4_assigned_model()

    results = analyze(model, case_id="LC1")

    expected_weight_1 = 7850.0 * 9.815 * 0.002 * 5.0
    expected_weight_2 = 7700.0 * 9.815 * 0.004 * 5.0
    expected_weight_3 = 7850.0 * 9.815 * 0.002 * 5.0

    expected_total = (
        expected_weight_1
        + expected_weight_2
        + expected_weight_3
    )

    assert results.is_mock is False
    assert results.solver_used != "MOCK"

    assert results.member_types == {
        1: "truss3d",
        2: "truss3d",
        3: "truss3d",
    }

    assert results.total_member_weight == pytest.approx(
        expected_total,
        rel=2e-8,
    )

    assert results.total_applied_gravity == pytest.approx(
        expected_total,
        rel=2e-8,
    )

    assert results.load_check_error == pytest.approx(
        0.0,
        abs=1e-12,
    )

    assert results.options_used == {}

    assert any(
        "ASSIGNED PROPERTIES" in warning
        for warning in results.warnings
    )

    assert not any(
        "PROVISIONAL INPUT" in warning
        for warning in results.warnings
    )

    assert results.equilibrium_error < 1e-10


def test_assigned_property_api_rejects_group_ratio_options():
    model = _configured_b4_assigned_model()

    with pytest.raises(
        AnalysisError,
        match="do not apply to assigned section properties",
    ):
        analyze(
            model,
            options={"A0": 0.02},
        )

def test_real_api_passes_assigned_frame_properties_to_solver():
    model = _configured_assigned_frame_cantilever()

    results = analyze(model)

    assert results.is_mock is False
    assert results.member_types == {1: "frame3d"}

    assert 1 in results.member_end_actions
    assert len(results.member_end_actions[1]["i"]) == 6
    assert len(results.member_end_actions[1]["j"]) == 6

    assert results.total_member_weight > 0.0
    assert results.load_check_error == pytest.approx(
        0.0,
        abs=1e-12,
    )

def test_public_api_applies_external_nodal_load_to_assigned_frame():
    """Verify external nodal loads through the public analysis API."""

    model = _configured_assigned_frame_cantilever()

    results = analyze_with_loads(
        model,
        nodal_loads={
            2: {
                "uz": -1000.0,
            },
        },
        case_id="B2A_API",
    )

    # Confirm this is a real analysis.
    assert results.is_mock is False
    assert results.case_id == "B2A_API"

    # Confirm the member is treated as a 3D frame.
    assert results.member_types == {1: "frame3d"}

    # The cantilever tip must deflect downward.
    assert results.nodes[2].uz < 0.0

    # The fixed support must provide an upward reaction.
    assert results.reactions[1].fz > 0.0

    # The vertical reaction should balance the applied load.
    assert results.reactions[1].fz == pytest.approx(
        1000.0,
        rel=1e-6,
    )

    # Confirm frame end actions are returned.
    assert 1 in results.member_end_actions
    assert len(results.member_end_actions[1]["i"]) == 6
    assert len(results.member_end_actions[1]["j"]) == 6

    # Confirm global equilibrium.
    assert results.equilibrium_error < 1e-9


def test_public_api_applies_distributed_load_to_assigned_frame():
    """Verify downward frame UDL through the public analysis API."""

    model = _configured_assigned_frame_cantilever()

    results = analyze_with_loads(
        model,
        member_loads={
            1: {
                "q_z": -10000.0,
            },
        },
        case_id="B2B_API",
    )

    # Confirm this is a real analysis.
    assert results.is_mock is False
    assert results.case_id == "B2B_API"

    # Confirm the member is treated as a 3D frame.
    assert results.member_types == {1: "frame3d"}

    # The downward UDL must produce a downward tip displacement.
    assert results.nodes[2].uz < 0.0

    # Total distributed load = 10,000 N/m * 4 m.
    # The fixed support must provide an equal upward reaction.
    assert results.reactions[1].fz == pytest.approx(
        40000.0,
        rel=1e-6,
    )

    # The fixed support must resist the 80,000 N.m applied moment.
    assert abs(results.reactions[1].my) == pytest.approx(
        80000.0,
        rel=1e-6,
    )

    # Confirm frame end actions are returned.
    assert 1 in results.member_end_actions
    assert len(results.member_end_actions[1]["i"]) == 6
    assert len(results.member_end_actions[1]["j"]) == 6

    # Confirm global equilibrium.
    assert results.equilibrium_error < 1e-9


def test_public_api_matches_b2a_cantilever_benchmark():
    """Verify B2a reference values through the public analysis API."""

    model = _configured_assigned_frame_cantilever()

    P = 20000.0
    L = 4.0
    E = 200e9
    I = 8.0e-5

    results = analyze_with_loads(
        model,
        nodal_loads={
            2: {
                "uz": -P,
            },
        },
        case_id="B2A_BENCHMARK_API",
    )

    # Confirm this is a real analysis.
    assert results.is_mock is False
    assert results.case_id == "B2A_BENCHMARK_API"

    # Vertical support reaction.
    assert results.reactions[1].fz == pytest.approx(
        P,
        rel=1e-6,
    )

    # Fixed-root bending moment.
    assert abs(results.reactions[1].my) == pytest.approx(
        P * L,
        rel=1e-6,
    )

    # Free-tip vertical displacement.
    expected_deflection = -P * L**3 / (3.0 * E * I)

    assert results.nodes[2].uz == pytest.approx(
        expected_deflection,
        rel=1e-6,
        abs=1e-9,
    )

    # Free-tip rotation about global Y.
    expected_rotation = P * L**2 / (2.0 * E * I)

    assert abs(results.nodes[2].ry) == pytest.approx(
        expected_rotation,
        rel=1e-6,
    )

    # Confirm frame end actions are returned.
    assert 1 in results.member_end_actions
    assert len(results.member_end_actions[1]["i"]) == 6
    assert len(results.member_end_actions[1]["j"]) == 6

    # Global equilibrium.
    assert results.equilibrium_error < 1e-9


def test_public_api_matches_b2b_cantilever_benchmark():
    """Verify B2b reference values through the public analysis API."""

    model = _configured_assigned_frame_cantilever()

    w = 10000.0
    L = 4.0
    E = 200e9
    I = 8.0e-5

    results = analyze_with_loads(
        model,
        member_loads={
            1: {
                "q_z": -w,
            },
        },
        case_id="B2B_BENCHMARK_API",
    )

    # Confirm this is a real analysis.
    assert results.is_mock is False
    assert results.case_id == "B2B_BENCHMARK_API"

    # Total vertical support reaction.
    assert results.reactions[1].fz == pytest.approx(
        w * L,
        rel=1e-6,
    )

    # Fixed-root bending moment.
    assert abs(results.reactions[1].my) == pytest.approx(
        w * L**2 / 2.0,
        rel=1e-6,
    )

    # Free-tip vertical displacement.
    expected_deflection = -w * L**4 / (8.0 * E * I)

    assert results.nodes[2].uz == pytest.approx(
        expected_deflection,
        rel=1e-6,
        abs=1e-9,
    )

    # Free-tip rotation about global Y.
    expected_rotation = w * L**3 / (6.0 * E * I)

    assert abs(results.nodes[2].ry) == pytest.approx(
        expected_rotation,
        rel=1e-6,
    )

    # Confirm frame end actions are returned.
    assert 1 in results.member_end_actions
    assert len(results.member_end_actions[1]["i"]) == 6
    assert len(results.member_end_actions[1]["j"]) == 6

    # Global equilibrium.
    assert results.equilibrium_error < 1e-9


def test_public_api_matches_b1_four_element_beam_benchmark():
    """Verify B1 through the public API using four frame elements."""

    from core.frame3d import Frame3D

    number_of_elements = 4
    model = _configured_b1_beam(number_of_elements)

    W = 10000.0
    L = 6.0
    E = 200e9
    I = 8.0e-5
    EI = E * I

    # Apply the same downward uniform load to every member.
    member_loads = {
        member_id: {"q_z": -W}
        for member_id in range(1, number_of_elements + 1)
    }

    results = analyze_with_loads(
        model,
        member_loads=member_loads,
        case_id="B1_BENCHMARK_API",
    )

    assert results.is_mock is False
    assert results.case_id == "B1_BENCHMARK_API"
    assert results.member_types == {
        member_id: "frame3d"
        for member_id in range(1, number_of_elements + 1)
    }

    # Both vertical support reactions must be 30 kN.
    assert results.reactions[1].fz == pytest.approx(
        30000.0, rel=1e-6
    )
    assert results.reactions[number_of_elements + 1].fz == pytest.approx(
        30000.0, rel=1e-6
    )

    # Midspan is node 3, at x = 3 m.
    expected_deflection = -5.0 * W * L**4 / (384.0 * EI)

    assert results.nodes[3].uz == pytest.approx(
        expected_deflection,
        rel=1e-6,
        abs=1e-9,
    )

    # Check the end rotations.
    expected_rotation = W * L**3 / (24.0 * EI)

    assert abs(results.nodes[1].ry) == pytest.approx(
        expected_rotation, rel=1e-6
    )
    assert abs(results.nodes[5].ry) == pytest.approx(
        expected_rotation, rel=1e-6
    )

    # Recover the midspan section actions using the production
    # Frame3D station-action method on the left half of the beam.
    element = Frame3D(
        start_node_id=2,
        end_node_id=3,
        E=E,
        G=E / (2.0 * (1.0 + 0.30)),
        A=0.05,
        Iy=I,
        Iz=I,
        J=1.0e-4,
        start_coords=(1.5, 0.0, 0.0),
        end_coords=(3.0, 0.0, 0.0),
    )

    start_displacement = [
        results.nodes[2].ux,
        results.nodes[2].uy,
        results.nodes[2].uz,
        results.nodes[2].rx,
        results.nodes[2].ry,
        results.nodes[2].rz,
    ]

    end_displacement = [
        results.nodes[3].ux,
        results.nodes[3].uy,
        results.nodes[3].uz,
        results.nodes[3].rx,
        results.nodes[3].ry,
        results.nodes[3].rz,
    ]

    midspan_actions = element.station_actions(
        1.5,
        start_displacement,
        end_displacement,
        q_z=-W,
    )

    assert abs(midspan_actions["moment_y"]) == pytest.approx(
        45000.0, rel=1e-6
    )
    assert midspan_actions["shear_z"] == pytest.approx(
        0.0, abs=1e-6
    )

    # Global equilibrium.
    assert results.equilibrium_error < 1e-9



def test_public_api_matches_b3_portal_frame_benchmark():
    """Verify B3 reference values through the public analysis API."""

    model = _configured_b3_portal_frame()

    results = analyze_with_loads(
        model,
        nodal_loads={
            2: {
                "ux": 20000.0,
            },
        },
        case_id="B3_BENCHMARK_API",
    )

    # Confirm this is a real analysis.
    assert results.is_mock is False
    assert results.case_id == "B3_BENCHMARK_API"

    # Confirm all three members are 3D frames.
    assert results.member_types == {
        1: "frame3d",
        2: "frame3d",
        3: "frame3d",
    }

    # Joint B horizontal displacement.
    assert results.nodes[2].ux == pytest.approx(
        0.00533746976853,
        rel=1e-3,
    )

    # Joint C horizontal displacement.
    assert results.nodes[3].ux == pytest.approx(
        0.0053314721301,
        rel=1e-3,
    )

    # Joint rotations.
    assert abs(results.nodes[2].ry) == pytest.approx(
        0.0010014122259,
        rel=1e-3,
    )
    assert abs(results.nodes[3].ry) == pytest.approx(
        0.000999725390088,
        rel=1e-3,
    )

    # Horizontal support reactions.
    assert results.reactions[1].fx == pytest.approx(
        -10003.935950,
        rel=1e-3,
    )
    assert results.reactions[4].fx == pytest.approx(
        -9996.064050,
        rel=1e-3,
    )

    # Vertical support reactions.
    assert results.reactions[1].fz == pytest.approx(
        -5332.574923,
        rel=1e-3,
    )
    assert results.reactions[4].fz == pytest.approx(
        5332.574923,
        rel=1e-3,
    )

    # Base bending moments.
    assert abs(results.reactions[1].my) == pytest.approx(
        24013.520804,
        rel=1e-3,
    )
    assert abs(results.reactions[4].my) == pytest.approx(
        23991.029660,
        rel=1e-3,
    )

    # Confirm member end actions are available for all members.
    assert set(results.member_end_actions) == {1, 2, 3}

    for member_id in (1, 2, 3):
        assert len(results.member_end_actions[member_id]["i"]) == 6
        assert len(results.member_end_actions[member_id]["j"]) == 6

    # Global equilibrium.
    assert results.equilibrium_error < 1e-9



def test_public_api_obeys_linear_superposition():
    """Verify displacement, reaction, and member-action superposition."""

    point_load = {
        2: {
            "uz": -20000.0,
        },
    }

    distributed_load = {
        1: {
            "q_z": -10000.0,
        },
    }

    # Analyze the point load independently.
    point_results = analyze_with_loads(
        _configured_assigned_frame_cantilever(),
        nodal_loads=point_load,
        case_id="N7_POINT",
    )

    # Analyze the distributed load independently.
    udl_results = analyze_with_loads(
        _configured_assigned_frame_cantilever(),
        member_loads=distributed_load,
        case_id="N7_UDL",
    )

    # Analyze both loads acting together.
    combined_results = analyze_with_loads(
        _configured_assigned_frame_cantilever(),
        nodal_loads=point_load,
        member_loads=distributed_load,
        case_id="N7_COMBINED",
    )

    # Confirm all three are real analyses.
    assert point_results.is_mock is False
    assert udl_results.is_mock is False
    assert combined_results.is_mock is False

    # Confirm the same model nodes are returned.
    assert point_results.nodes.keys() == udl_results.nodes.keys()
    assert point_results.nodes.keys() == combined_results.nodes.keys()

    # Check all six displacement components at every node.
    displacement_fields = ("ux", "uy", "uz", "rx", "ry", "rz")

    for node_id in point_results.nodes:
        for field in displacement_fields:
            expected = (
                getattr(point_results.nodes[node_id], field)
                + getattr(udl_results.nodes[node_id], field)
            )

            actual = getattr(combined_results.nodes[node_id], field)

            assert actual == pytest.approx(
                expected,
                rel=1e-8,
                abs=1e-12,
            )

    # Check all six reaction components at every support.
    reaction_fields = ("fx", "fy", "fz", "mx", "my", "mz")

    assert point_results.reactions.keys() == udl_results.reactions.keys()
    assert point_results.reactions.keys() == combined_results.reactions.keys()

    for node_id in point_results.reactions:
        for field in reaction_fields:
            expected = (
                getattr(point_results.reactions[node_id], field)
                + getattr(udl_results.reactions[node_id], field)
            )

            actual = getattr(combined_results.reactions[node_id], field)

            assert actual == pytest.approx(
                expected,
                rel=1e-8,
                abs=1e-6,
            )

    # Check all six local member-end action components at both ends.
    assert point_results.member_end_actions.keys() == (
        udl_results.member_end_actions.keys()
    )
    assert point_results.member_end_actions.keys() == (
        combined_results.member_end_actions.keys()
    )

    for member_id in point_results.member_end_actions:
        for end in ("i", "j"):
            point_actions = point_results.member_end_actions[member_id][end]
            udl_actions = udl_results.member_end_actions[member_id][end]
            combined_actions = combined_results.member_end_actions[member_id][end]

            assert len(point_actions) == 6
            assert len(udl_actions) == 6
            assert len(combined_actions) == 6

            for i in range(6):
                expected = point_actions[i] + udl_actions[i]

                assert combined_actions[i] == pytest.approx(
                    expected,
                    rel=1e-8,
                    abs=1e-6,
                )

    # Confirm equilibrium for every load case.
    assert point_results.equilibrium_error < 1e-9
    assert udl_results.equilibrium_error < 1e-9
    assert combined_results.equilibrium_error < 1e-9
