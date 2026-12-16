from routes.events import _ics_escape


def test_ics_escape_strips_carriage_returns():
    out = _ics_escape("a\rb\r\nc\nd;e,f\\g")
    assert "\r" not in out
    assert out == "a\\nb\\nc\\nd\\;e\\,f\\\\g"
    assert _ics_escape(None) == ""
