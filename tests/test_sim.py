from herdcast.sim import run


def test_sim_is_deterministic_and_flat_earns_nothing():
    a = run(3, rounds=120)
    assert a == run(3, rounds=120)
    assert a["flat"] == 0.0
