from conftest import MEMBER, make_full_vehicle as make_vehicle, mdb


def test_no_legacy_collection_and_note_saves(member):
    assert "vehicle_private_notes" not in mdb.list_collection_names()
    vid = make_vehicle("p3note", MEMBER)
    r = member.get(f"/garage/{vid}/legacy-note")
    assert r.status_code in (404, 405), r.text
    r = member.put(f"/garage/{vid}/notes", json={"notes": "tscheck p3 note"})
    assert r.status_code == 200, r.text
    g = member.get(f"/garage/{vid}")
    assert g.status_code == 200 and g.json().get("notes") == "tscheck p3 note", g.text
    assert mdb.car_records.find_one({"id": vid})["notes"] == "tscheck p3 note"
