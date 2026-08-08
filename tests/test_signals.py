from watershed_watch.signals import is_priority_signal, robust_deviation_score


def test_robust_score_uses_floor_when_mad_is_zero() -> None:
    score = robust_deviation_score(30.0, 10.0, 0.0, 0.5)
    assert round(score, 6) == round(0.67448975 * 40.0, 6)


def test_priority_signal_uses_absolute_score() -> None:
    assert is_priority_signal(5.0)
    assert is_priority_signal(-6.0)
    assert not is_priority_signal(4.99)
