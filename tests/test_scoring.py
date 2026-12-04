from herdcast.scoring import Ledger, coin_score, round_score, score_round


def test_coin_flip_scores_zero():
    assert coin_score(0.5, 1) == 0 and coin_score(0.5, 0) == 0


def test_right_side_positive_wrong_side_negative():
    assert coin_score(0.7, 1) > 0 and coin_score(0.7, 0) < 0


def test_missing_outcome_ignored():
    assert round_score([0.9, 0.5], [1, None]) == coin_score(0.9, 1)


def test_duplicates_share_one_score():
    f = {"a": (0.7, 0.7), "b": (0.7, 0.7), "c": (0.6, 0.4)}
    s = score_round(f, [1, 1], ["a", "b", "c", "d"])
    assert s["a"] == s["b"] == round_score([0.7, 0.7], [1, 1]) / 2
    assert s["d"] == 0.0


def test_ema_and_weights():
    led = Ledger(alpha=0.5)
    led.update({"a": 0.2, "b": -0.2, "owner": 0.0})
    assert led.skill == {"a": 0.1, "b": -0.1, "owner": 0.0}
    assert led.weights(["owner", "a", "b"], owner="owner") == {"owner": 0.0, "a": 1.0, "b": 0.0}


def test_all_negative_goes_to_owner():
    led = Ledger()
    led.update({"a": -0.1})
    assert led.weights(["owner", "a"], owner="owner") == {"owner": 1.0, "a": 0.0}
