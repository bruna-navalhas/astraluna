import pytest

from astraluna.zodiac import Sign, format_position, zodiac_position


@pytest.mark.parametrize(
    ("longitude", "sign", "degree"),
    [
        (0.0, Sign.ARIES, 0.0),
        (29.5, Sign.ARIES, 29.5),
        (30.0, Sign.TAURUS, 0.0),
        (189.3, Sign.LIBRA, 9.3),
        (359.99, Sign.PISCES, 29.99),
    ],
)
def test_longitude_maps_to_sign_and_degree(longitude, sign, degree):
    position = zodiac_position(longitude)
    assert position.sign is sign
    assert position.degree == pytest.approx(degree)


@pytest.mark.parametrize(
    ("longitude", "sign", "degree"),
    [
        (360.0, Sign.ARIES, 0.0),
        (370.0, Sign.ARIES, 10.0),
        (-10.0, Sign.PISCES, 20.0),
    ],
)
def test_longitude_outside_circle_is_normalised(longitude, sign, degree):
    position = zodiac_position(longitude)
    assert position.sign is sign
    assert position.degree == pytest.approx(degree)


def test_sign_has_portuguese_name():
    assert Sign.LIBRA.pt == "Balança"
    assert Sign.ARIES.pt == "Carneiro"


@pytest.mark.parametrize(
    ("longitude", "expected"),
    [
        (189.3, "9°18' Balança"),
        (0.0, "0°00' Carneiro"),
        (59.999999, "29°59' Touro"),
    ],
)
def test_format_position_in_degrees_and_minutes(longitude, expected):
    assert format_position(zodiac_position(longitude)) == expected


def test_tiny_negative_longitude_does_not_overflow_the_circle():
    # In floating point, -1e-20 % 360 == 360.0, which would point past Pisces.
    position = zodiac_position(-1e-20)
    assert position.sign is Sign.ARIES
    assert position.degree == pytest.approx(0.0)
