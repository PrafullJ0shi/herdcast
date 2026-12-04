import pytest

from herdcast.protocol import Forecast, PayloadError, clip, decode, encode


def test_round_trip():
    f = Forecast(1796400000, (0.53, 0.48, 0.5, 0.61))
    assert encode(f) == "hc1|1796400000|53,48,50,61"
    assert decode(encode(f)) == f


def test_clip_bounds():
    assert clip(0.0) == 0.02 and clip(1.0) == 0.98 and clip(0.4) == 0.4
    assert encode(Forecast(1, (0, 1, 0.5, 0.5))) == "hc1|1|2,98,50,50"


@pytest.mark.parametrize("bad", ["", "hc0|1|50,50,50,50", "hc1|x|50,50,50,50", "hc1|1|50,50", "hc1|1|50,50,50,150"])
def test_bad_payloads(bad):
    with pytest.raises(PayloadError):
        decode(bad)
