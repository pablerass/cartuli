import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from cartuli.__main__ import main, parse_args


def test_args():
    assert parse_args([]).definition_file == Path("Cartulifile.yml")
    assert parse_args(['Cf.yml']).definition_file == Path("Cf.yml")
    with pytest.raises(SystemExit):
        parse_args(['Cf1.yml', 'Cf2.yml'])


def test_no_trace_output(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'Cartulifile.yml').write_text('outputs: {}')
    monkeypatch.setattr(sys, 'argv', ['cartuli'])
    assert main() == 0


def test_trace_output_after_shutdown(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'Cartulifile.yml').write_text('outputs: {}')
    monkeypatch.setattr(sys, 'argv', ['cartuli', '-T', 'trace.html'])
    with patch('cartuli.__main__.ProcessTracer') as factory, patch('cartuli.__main__.trace_output') as output:
        tracer = factory.return_value
        output.side_effect = lambda *_: tracer.wait_and_stop.assert_called_once_with()
        assert main() == 0
        output.assert_called_once_with(tracer, Path('trace.html'))


def test_trace_shutdown_on_failure(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'argv', ['cartuli', '-T', 'trace.html'])
    with patch('cartuli.__main__.ProcessTracer') as factory:
        with pytest.raises(FileNotFoundError):
            main()
        factory.return_value.wait_and_stop.assert_called_once_with()
