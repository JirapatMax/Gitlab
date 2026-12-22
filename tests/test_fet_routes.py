from app import app


def test_fet_get_ok():
    client = app.test_client()
    r = client.get("/fet")
    assert r.status_code == 200
    assert b"FET" in r.data


def test_fet_post_ee02_shows_qpoint_and_graphs():
    client = app.test_client()
    r = client.post("/fet", data={"case": "EE02", "vdd": "15", "rd": "2", "rs": "1", "idss": "8", "vp": "-4"})
    assert r.status_code == 200
    body = r.data.decode()
    assert ("2.00 mA" in body or "2 mA" in body or "2.0 mA" in body)
    assert "VGSQ" in body and "VDSQ" in body
    assert "<svg" in body


def test_fet_post_invalid_shows_error_not_old_result():
    client = app.test_client()
    r = client.post("/fet", data={"case": "EE07", "vdd": "15", "rd": "2", "rs": "0", "vt": "2", "k": "1", "vg": "bad"})
    assert r.status_code == 400
