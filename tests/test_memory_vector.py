from memrouter import Memory
from memrouter.providers.vector import VectorProvider

from conftest import hash_embed


def make(tmp_path, user="alice"):
    prov = VectorProvider(store_path=tmp_path / "vec.json", embed=hash_embed)
    return Memory(prov, user_id=user, log_path=tmp_path / "m.log")


def test_add_then_search(tmp_path):
    mem = make(tmp_path)
    r = mem.add([
        {"role": "user", "content": "I'm moving to Lisbon in March."},
        {"role": "assistant", "content": "Nice. Lisbon in spring is lovely."},
    ])
    mem.add("My dog is called Rex.")
    assert r.add_id and len(r.refs) == 2 and r.provider == "vector"

    res = mem.search("Which city am I moving to?", limit=1)
    assert "Lisbon" in res.hits[0].text
    assert res.latency_ms >= 0
    assert res.context.startswith("- ")


def test_users_are_isolated(tmp_path):
    mem = make(tmp_path)
    mem.add("secret: alice likes tea", user_id="alice")
    mem.add("secret: bob likes coffee", user_id="bob")
    assert all("alice" in h.text for h in mem.search("secret", user_id="alice").hits)
    assert all("bob" in h.text for h in mem.search("secret", user_id="bob").hits)


def test_delete_and_update_hit_provider_and_log(tmp_path):
    mem = make(tmp_path)
    a = mem.add("I live in Paris.")
    assert mem.search("Paris").hits
    mem.delete(a.add_id)
    assert not mem.search("Paris").hits
    assert mem.log.get(a.add_id) is None

    b = mem.add("I work at Acme.")
    mem.update(b.add_id, [{"role": "user", "content": "I work at Globex."}])
    texts = mem.search("work").texts
    assert any("Globex" in t for t in texts) and not any("Acme" in t for t in texts)
    assert mem.log.get(b.add_id).messages[0]["content"] == "I work at Globex."


def test_reset(tmp_path):
    mem = make(tmp_path)
    mem.add("anything")
    mem.reset()
    assert not mem.search("anything").hits
    assert mem.log.surviving_adds() == []


def test_no_log(tmp_path):
    prov = VectorProvider(store_path=tmp_path / "vec.json", embed=hash_embed)
    mem = Memory(prov, log_path=None)
    mem.add("x")
    assert mem.log is None
