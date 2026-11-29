from memrouter import Memory, migrate
from memrouter.cli import main
from memrouter.providers.vector import VectorProvider

from conftest import hash_embed


def test_migrate_replays_surviving_adds(tmp_path):
    log = tmp_path / "m.log"
    src = Memory(VectorProvider(store_path=tmp_path / "a.json", embed=hash_embed), log_path=log)
    keep = src.add("I'm moving to Lisbon in March.")
    gone = src.add("Forget this one.")
    src.delete(gone.add_id)

    dst = VectorProvider(store_path=tmp_path / "b.json", embed=hash_embed)
    report = migrate(dst, log_path=log)
    assert report.adds == 1 and report.messages == 1 and not report.failed

    assert "Lisbon" in dst.search("Lisbon", user_id="default").hits[0].text
    assert not dst.search("Forget", user_id="default").hits or "Lisbon" in dst.search("Forget", user_id="default").hits[0].text

    # The log now points at the new provider's refs, so a later delete works there.
    rec = Memory(dst, log_path=log).log.get(keep.add_id)
    assert rec.provider == "vector" and rec.refs


def test_migrate_dry_run_and_failures(tmp_path):
    log = tmp_path / "m.log"
    src = Memory(VectorProvider(store_path=tmp_path / "a.json", embed=hash_embed), log_path=log)
    src.add("one")
    src.add("two", user_id="bob")

    report = migrate(VectorProvider(store_path=tmp_path / "b.json", embed=hash_embed), log_path=log, dry_run=True)
    assert report.adds == 2 and report.users == {"default", "bob"}

    def boom(texts):
        raise RuntimeError("quota")

    report = migrate(VectorProvider(store_path=tmp_path / "c.json", embed=boom), log_path=log, user_id="bob")
    assert report.adds == 0 and len(report.failed) == 1 and "quota" in report.failed[0][1]


def test_cli(tmp_path, capsys):
    log = tmp_path / "m.log"
    Memory(VectorProvider(store_path=tmp_path / "a.json", embed=hash_embed), log_path=log).add("hello")

    assert main(["providers"]) == 0
    assert "vector" in capsys.readouterr().out

    assert main(["log", "stats", "--log", str(log)]) == 0
    assert '"live_adds": 1' in capsys.readouterr().out

    assert main(["migrate", "--to", "nope", "--log", str(log), "--dry-run"]) == 2
    assert "Unknown provider" in capsys.readouterr().err
