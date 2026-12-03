import pytest

from core.rev3_cases import (
    all_combinations, asd_combinations, combine_all, equilibrium_errors,
    lrfd_combinations, run_rev3_cases,
)

MODEL, CASES, APPLIED = run_rev3_cases()


def test_all_cases_present():
    assert set(CASES) == {"SW", "RD", "RL", "PL", "W_X", "W_Y", "E_X", "E_Y"}


def test_equilibrium_every_case():
    for cid, err in equilibrium_errors(CASES, APPLIED).items():
        assert err < 1e-6, cid


def test_dead_to_live_response_ratio_is_load_ratio():
    rd = CASES["RD"].nodes[5].uz
    rl = CASES["RL"].nodes[5].uz
    assert rd / rl == pytest.approx(5.0 / 3.0, rel=1e-9)


def test_wind_x_sways_positive_x():
    assert CASES["W_X"].nodes[2].ux > 0.0


def test_combination_ids_unique():
    ids = [c.combination_id for c in all_combinations()]
    assert len(ids) == len(set(ids))
    assert lrfd_combinations() and asd_combinations()


def test_lrfd_1_2D_plus_1_6L_is_linear_superposition():
    combos, combined = combine_all(CASES)
    got = combined["LRFD-C203-2"]["nodes"][5]["uz"]
    n = lambda c: CASES[c].nodes[5].uz
    want = 1.2 * (n("SW") + n("RD")) + 1.6 * (n("RL") + n("PL"))
    assert got == pytest.approx(want, rel=1e-9)