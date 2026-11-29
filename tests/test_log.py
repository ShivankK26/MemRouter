from memrouter.log import ReplayLog


def test_add_update_delete_reset(tmp_path):
    log = ReplayLog(tmp_path / "m.log")
    log.add("a1", "alice", [{"role": "user", "content": "one"}], provider="vector", refs=["r1"])
    log.add("a2", "alice", [{"role": "user", "content": "two"}])
    log.add("b1", "bob", [{"role": "user", "content": "three"}])

    assert [r.id for r in log.surviving_adds()] == ["a1", "a2", "b1"]

    log.update("a1", [{"role": "user", "content": "one, edited"}])
    assert log.get("a1").messages[0]["content"] == "one, edited"
    assert log.get("a1").refs == ["r1"]  # refs kept when update names no provider

    log.delete("a2")
    assert [r.id for r in log.surviving_adds("alice")] == ["a1"]

    log.reset("alice")
    assert [r.id for r in log.surviving_adds()] == ["b1"]

    s = log.stats()
    assert s["live_adds"] == 1 and s["users"] == ["alice", "bob"]


def test_corrupt_lines_are_skipped(tmp_path):
    p = tmp_path / "m.log"
    p.write_text('{"v":1,"op":"add","ts":0,"id":"x","user_id":"u","messages":[]}\nnot json\n\n')
    assert [r.id for r in ReplayLog(p).surviving_adds()] == ["x"]


def test_missing_log_is_empty(tmp_path):
    assert ReplayLog(tmp_path / "nope.log").surviving_adds() == []
