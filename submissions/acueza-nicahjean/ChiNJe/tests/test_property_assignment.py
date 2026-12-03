import pytest

from core.errors import AnalysisError
from core.model import Model, Node, Member, Section, Material
from core.property_assignment import resolve_member_properties


def _base_model():
    return Model(
        name="Property assignment test",
        nodes=[
            Node(1, 0.0, 0.0, 0.0),
            Node(2, 2.0, 0.0, 0.0),
            Node(3, 4.0, 0.0, 0.0),
        ],
        members=[
            Member(20, 1, 2, "TEST", "S1", "M1"),
            Member(10, 2, 3, "TEST", "S2", "M2"),
        ],
        sections=[
            Section(
                section_id="S1",
                area=0.002,
            ),
            Section(
                section_id="S2",
                area=0.004,
            ),
        ],
        materials=[
            Material(
                material_id="M1",
                elastic_modulus=200e9,
                poissons_ratio=0.30,
                density=7850.0,
            ),
            Material(
                material_id="M2",
                elastic_modulus=190e9,
                poissons_ratio=0.28,
                density=7700.0,
            ),
        ],
    )


def test_resolver_returns_properties_in_model_member_order():
    model = _base_model()

    result = resolve_member_properties(model)

    assert result.member_ids == [20, 10]
    assert result.section_ids == ["S1", "S2"]
    assert result.material_ids == ["M1", "M2"]

    assert result.per_member_E == pytest.approx(
        [200e9, 190e9]
    )
    assert result.per_member_A == pytest.approx(
        [0.002, 0.004]
    )
    assert result.per_member_density == pytest.approx(
        [7850.0, 7700.0]
    )


def test_resolver_defaults_all_members_to_truss3d():
    model = _base_model()

    result = resolve_member_properties(model)

    assert result.member_types == {
        20: "truss3d",
        10: "truss3d",
    }
    assert result.frame_properties_by_member == {}


def test_resolver_supports_explicit_member_types():
    model = _base_model()

    # Supply the required frame-section properties for member 20.
    model.sections[0].moment_of_inertia_y = 8.0e-6
    model.sections[0].moment_of_inertia_z = 5.0e-6
    model.sections[0].torsional_constant = 1.2e-5

    result = resolve_member_properties(
        model,
        member_types={
            20: "frame3d",
            10: "truss3d",
        },
    )

    assert result.member_types[20] == "frame3d"
    assert result.member_types[10] == "truss3d"

    assert 20 in result.frame_properties_by_member
    assert 10 not in result.frame_properties_by_member

    frame = result.frame_properties_by_member[20]

    assert frame["Iy"] == pytest.approx(8.0e-6)
    assert frame["Iz"] == pytest.approx(5.0e-6)
    assert frame["J"] == pytest.approx(1.2e-5)


def test_resolver_rejects_unassigned_section():
    model = _base_model()
    model.members[0].section_id = "UNASSIGNED"

    with pytest.raises(AnalysisError, match="unassigned"):
        resolve_member_properties(model)


def test_resolver_rejects_unassigned_material():
    model = _base_model()
    model.members[0].material_id = "UNASSIGNED"

    with pytest.raises(AnalysisError, match="unassigned"):
        resolve_member_properties(model)


def test_resolver_rejects_unknown_section_reference():
    model = _base_model()
    model.members[0].section_id = "UNKNOWN"

    with pytest.raises(AnalysisError, match="unknown section"):
        resolve_member_properties(model)


def test_resolver_rejects_unknown_material_reference():
    model = _base_model()
    model.members[0].material_id = "UNKNOWN"

    with pytest.raises(AnalysisError, match="unknown material"):
        resolve_member_properties(model)


def test_resolver_rejects_duplicate_section_ids():
    model = _base_model()
    model.sections.append(
        Section(section_id="S1", area=0.003)
    )

    with pytest.raises(AnalysisError, match="Duplicate section ID"):
        resolve_member_properties(model)


def test_resolver_rejects_duplicate_material_ids():
    model = _base_model()
    model.materials.append(
        Material(
            material_id="M1",
            elastic_modulus=200e9,
            density=7850.0,
        )
    )

    with pytest.raises(AnalysisError, match="Duplicate material ID"):
        resolve_member_properties(model)


@pytest.mark.parametrize(
    "field,value",
    [
        ("area", 0.0),
        ("area", -0.01),
        ("area", float("nan")),
        ("elastic_modulus", 0.0),
        ("elastic_modulus", float("inf")),
        ("density", -1.0),
        ("density", float("nan")),
    ],
)
def test_resolver_rejects_invalid_truss_properties(field, value):
    model = _base_model()

    if field == "area":
        model.sections[0].area = value
    else:
        setattr(model.materials[0], field, value)

    with pytest.raises(AnalysisError):
        resolve_member_properties(model)


def test_frame_resolver_returns_explicit_local_properties():
    model = _base_model()

    model.sections[0].moment_of_inertia_y = 8.0e-6
    model.sections[0].moment_of_inertia_z = 5.0e-6
    model.sections[0].torsional_constant = 1.2e-5

    result = resolve_member_properties(
        model,
        member_types={20: "frame3d"},
    )

    frame = result.frame_properties_by_member[20]

    assert frame["E"] == pytest.approx(200e9)
    assert frame["A"] == pytest.approx(0.002)
    assert frame["Iy"] == pytest.approx(8.0e-6)
    assert frame["Iz"] == pytest.approx(5.0e-6)
    assert frame["J"] == pytest.approx(1.2e-5)
    assert frame["poisson_ratio"] == pytest.approx(0.30)
    assert frame["G"] == pytest.approx(
        200e9 / (2.0 * (1.0 + 0.30))
    )


def test_frame_resolver_does_not_reuse_legacy_inertia_for_iy_and_iz():
    model = _base_model()

    # A single legacy inertia value is not enough to identify
    # both local-axis second moments of area.
    model.sections[0].moment_of_inertia = 7.0e-6
    model.sections[0].torsional_constant = 1.2e-5

    with pytest.raises(
        AnalysisError,
        match="moment_of_inertia_y",
    ):
        resolve_member_properties(
            model,
            member_types={20: "frame3d"},
        )


def test_frame_resolver_rejects_missing_iz():
    model = _base_model()

    model.sections[0].moment_of_inertia_y = 8.0e-6
    model.sections[0].torsional_constant = 1.2e-5

    with pytest.raises(
        AnalysisError,
        match="moment_of_inertia_z",
    ):
        resolve_member_properties(
            model,
            member_types={20: "frame3d"},
        )


def test_frame_resolver_rejects_invalid_poisson_ratio():
    model = _base_model()

    model.materials[0].poissons_ratio = 0.50
    model.sections[0].moment_of_inertia_y = 8.0e-6
    model.sections[0].moment_of_inertia_z = 5.0e-6
    model.sections[0].torsional_constant = 1.2e-5

    with pytest.raises(
        AnalysisError,
        match="less than 0.5",
    ):
        resolve_member_properties(
            model,
            member_types={20: "frame3d"},
        )


def test_resolver_rejects_unknown_member_type():
    model = _base_model()

    with pytest.raises(
        AnalysisError,
        match="Unsupported member type",
    ):
        resolve_member_properties(
            model,
            member_types={20: "beam2d"},
        )


def test_section_local_inertias_survive_serialization():
    section = Section(
        section_id="S1",
        area=0.002,
        moment_of_inertia_y=8.0e-6,
        moment_of_inertia_z=5.0e-6,
        torsional_constant=1.2e-5,
    )

    restored = Section.from_dict(section.to_dict())

    assert restored == section
    assert restored.moment_of_inertia_y == pytest.approx(8.0e-6)
    assert restored.moment_of_inertia_z == pytest.approx(5.0e-6)