"""getch without a terminal: importable anywhere, a clear error or a pipe fallback."""

import io
import os
import sys

import pytest

from keyboardstream2py import getch as g


# On Windows the implementation is msvcrt, which reads the console and would block a test.
not_windows = pytest.mark.skipif(
    sys.platform.startswith("win"), reason="msvcrt reads the console, not stdin"
)


def test_importing_never_needs_a_terminal(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("x"))  # no fileno, like a notebook
    import importlib

    importlib.reload(g)  # the module-level getch is built without touching stdin
    assert g.getch._impl is None


@not_windows
def test_stdin_without_a_file_gives_a_clear_error(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("x"))
    with pytest.raises(g.NotATerminalError, match="needs a terminal"):
        g._Getch(True).blocking()
    with pytest.raises(g.NotATerminalError):
        g._Getch(True)()


@not_windows
def test_a_piped_stdin_is_read_character_by_character(monkeypatch):
    r, w = os.pipe()
    os.write(w, b"ab")
    with os.fdopen(r) as stdin:
        monkeypatch.setattr(sys, "stdin", stdin)
        getch = g._Getch(True)
        assert (getch.blocking(), getch.blocking()) == ("a", "b")
        nb = g._Getch(False)
        assert nb.non_blocking() is None  # nothing left to read, and it does not block
        getch.restore_settings()  # nothing to restore, and it does not fail
    os.close(w)


def test_a_missing_private_attribute_is_not_resolved_through_stdin(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("x"))
    with pytest.raises(AttributeError):
        g._Getch(True)._nope
