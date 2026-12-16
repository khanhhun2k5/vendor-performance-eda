from pathlib import Path
import pytest

from dashboard import Dashboard


def test_publish_reload_and_rollback(tmp_path):
    source = tmp_path / 'nguồn.csv'
    source.write_bytes(b'initial')

    def build(path):
        (path / 'analytics.db').write_bytes(source.read_bytes())
        (path / 'data.js').write_bytes(source.read_bytes())

    app = Dashboard(tmp_path, [source], build)
    app.tick()
    assert not app.current and app.phase == 'settling'
    app.tick()
    first = app.current
    assert first and Dashboard(tmp_path, [source], build).current == first
    source.write_bytes(b'update')
    app.tick()
    app.build = lambda _: source.write_bytes(b'changed during build')
    with pytest.raises(RuntimeError):
        app.tick()
    assert Dashboard(tmp_path, [source], build).current == first
    app.build = build
    app.tick()
    app.tick()
    assert app.current != first
    assert (tmp_path / app.current['version'] / 'data.js').read_bytes() == source.read_bytes()
    assert (tmp_path / first['version'] / 'data.js').read_bytes() == b'initial'
    source.write_bytes(b'')
    with pytest.raises(ValueError):
        app.tick()
    assert app.current == Dashboard(tmp_path, [source], build).current
