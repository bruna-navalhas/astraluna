from astraluna.retrogrades import houses_crossed

EQUAL = tuple(float(30 * i) for i in range(12))  # house 1 = 0-30°, house 2 = 30-60°, ...


def test_stays_in_one_house():
    assert houses_crossed(25.0, 15.0, EQUAL) == [1]


def test_crosses_one_cusp_going_backwards():
    # From 65° to 50°: starts in house 3 (60-90°), ends in house 2 (30-60°).
    assert houses_crossed(65.0, 50.0, EQUAL) == [3, 2]


def test_crosses_two_cusps():
    assert houses_crossed(100.0, 50.0, EQUAL) == [4, 3, 2]


def test_goes_backwards_across_zero_aries():
    # From 5° to 345°: house 1, then house 12.
    assert houses_crossed(5.0, 345.0, EQUAL) == [1, 12]


def test_each_house_is_listed_once():
    result = houses_crossed(100.0, 50.0, EQUAL)
    assert len(result) == len(set(result))
