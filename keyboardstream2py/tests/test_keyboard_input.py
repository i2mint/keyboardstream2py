"""The reader and getch on pipes, on a pseudo-terminal, and on a pretended Windows console."""

import io
import os
import sys
import threading
import time
import types
from contextlib import contextmanager

import pytest

from keyboardstream2py import KeyboardInputSourceReader
from keyboardstream2py import getch as g

not_windows = pytest.mark.skipif(
    sys.platform.startswith("win"), reason="msvcrt reads the console, not stdin"
)
PATIENCE_S = 10  # for a loaded machine; nothing waits this long when all is well


def wait_until(condition):
    deadline = time.monotonic() + PATIENCE_S
    while not condition():
        assert time.monotonic() < deadline, "waited too long"
        time.sleep(0.005)


@contextmanager
def piped_stdin(monkeypatch, sent=b"", *, ended=False):
    r, w = os.pipe()
    os.write(w, sent)
    if ended:
        os.close(w)
    with os.fdopen(r, encoding="utf-8") as stdin:
        monkeypatch.setattr(sys, "stdin", stdin)
        try:
            yield w
        finally:
            if not ended:
                os.close(w)


@contextmanager
def terminal_stdin(monkeypatch):
    pty = pytest.importorskip("pty")
    master, slave = pty.openpty()

    def show():  # a terminal shows what it is sent; without that, changing modes waits
        try:
            while os.read(master, 1024):
                pass
        except OSError:
            pass

    threading.Thread(target=show, daemon=True).start()
    with os.fdopen(slave, encoding="utf-8", newline="\n") as stdin:
        monkeypatch.setattr(sys, "stdin", stdin)
        yield master


def echoes(fd):
    import termios

    return bool(termios.tcgetattr(fd)[3] & termios.ECHO)


def characters(reader):
    return [char for _, _, char in iter(reader.read, None)]


@not_windows
def test_reading_stops_at_the_end_of_a_pipe(monkeypatch):
    with piped_stdin(monkeypatch, b"ab", ended=True):
        with KeyboardInputSourceReader() as reader:
            wait_until(lambda: len(reader.data) >= 2)
            wait_until(lambda: not reader.is_alive())
            assert characters(reader) == ["a", "b"]


@not_windows
def test_blocking_says_the_input_has_ended_with_an_empty_string(monkeypatch):
    with piped_stdin(monkeypatch, b"a", ended=True):
        getch = g._Getch(True)
        assert [getch.blocking() for _ in range(3)] == ["a", "", ""]
        assert getch.non_blocking() is None


@not_windows
def test_iterating_ends_with_a_pipe(monkeypatch):
    with piped_stdin(monkeypatch, b"ab", ended=True):
        with KeyboardInputSourceReader() as reader:
            chars = []
            looping = threading.Thread(
                target=lambda: chars.extend(char for _, _, char in reader), daemon=True
            )
            looping.start()
            looping.join(PATIENCE_S)
            assert not looping.is_alive()
            assert chars == ["a", "b"]


@not_windows
def test_a_reader_can_be_opened_again(monkeypatch):
    reader = KeyboardInputSourceReader()
    with piped_stdin(monkeypatch) as w:
        for sent in (b"ab", b"cd", b"ef"):
            with reader:
                os.write(w, sent)
                wait_until(lambda: len(reader.data) == 2)
                items = list(iter(reader.read, None))
                assert [item[0] for item in items] == [0, 1]
                assert "".join(item[2] for item in items).encode() == sent
            assert not reader.is_alive()


@not_windows
def test_opening_twice_leaves_one_thread_reading(monkeypatch):
    reader = KeyboardInputSourceReader()
    with piped_stdin(monkeypatch):
        reader.open()
        first = reader._worker
        reader.open()
        try:
            assert not first.is_alive()
            assert reader.is_alive()
        finally:
            reader.close()


@not_windows
def test_open_after_start_leaves_one_thread_reading(monkeypatch):
    reader = KeyboardInputSourceReader()
    with piped_stdin(monkeypatch, b"a"):
        reader.start()  # the reader is itself a thread, and was usable that way
        wait_until(lambda: characters(reader) == ["a"])
        reader.open()
        try:
            assert not threading.Thread.is_alive(reader)
            assert reader.is_alive()
        finally:
            reader.close()


@not_windows
def test_start_after_open_is_refused(monkeypatch):
    with piped_stdin(monkeypatch):
        with KeyboardInputSourceReader() as reader:
            with pytest.raises(RuntimeError):
                reader.start()


@not_windows
def test_a_key_pressed_after_close_is_not_taken(monkeypatch):
    with piped_stdin(monkeypatch) as w:
        with KeyboardInputSourceReader() as reader:
            pass
        assert not reader.is_alive()
        os.write(w, b"x")
        assert os.read(sys.stdin.fileno(), 1) == b"x"
        assert reader.read() is None


@not_windows
def test_open_says_that_there_is_no_terminal(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("x"))
    reader = KeyboardInputSourceReader()
    with pytest.raises(g.NotATerminalError):
        reader.open()
    assert not reader.is_alive()
    reader.close()  # nothing was opened, so there is nothing to complain about


@not_windows
def test_non_blocking_gives_all_that_is_waiting_in_a_pipe(monkeypatch):
    with piped_stdin(monkeypatch, "\x1b[Aé€".encode()):
        getch = g._Getch(False)
        assert [getch.non_blocking() for _ in range(6)] == [*"\x1b[Aé€", None]


@not_windows
def test_a_character_that_comes_in_two_parts_is_put_together(monkeypatch):
    first, second = "é".encode()[:1], "é".encode()[1:]
    with piped_stdin(monkeypatch, first) as w:
        getch = g._Getch(False)
        assert getch.non_blocking() is None
        os.write(w, second)
        assert getch.non_blocking() == "é"


@not_windows
@pytest.mark.parametrize("bad", [b"\xff", b"\xc3."])  # never right, and cut short
def test_bad_bytes_do_not_spoil_the_characters_after_them(monkeypatch, bad):
    with piped_stdin(monkeypatch, bad + b"ok"):
        getch = g._Getch(True)
        with pytest.raises(UnicodeDecodeError):
            getch.blocking()
        assert [getch.blocking(), getch.blocking()] == ["o", "k"]


@not_windows
def test_non_blocking_gives_all_the_keys_of_a_terminal(monkeypatch):
    with terminal_stdin(monkeypatch) as master:
        getch = g._Getch(False)
        os.write(master, b"\x1b[A")
        got = []
        wait_until(lambda: got.append(getch.non_blocking()) or len(got) > 100)
        assert "".join(filter(None, got)) == "\x1b[A"


@not_windows
def test_the_terminal_does_not_echo_until_the_reader_is_closed(monkeypatch):
    with terminal_stdin(monkeypatch) as master:
        fd = sys.stdin.fileno()
        assert echoes(fd)
        with KeyboardInputSourceReader() as reader:
            wait_until(lambda: not echoes(fd))
            for key in ("a", "\r", "é"):
                os.write(master, key.encode())
                item = []
                wait_until(lambda: item.append(reader.read()) or item[-1] is not None)
                assert item[-1][2] == key
                assert not echoes(fd)  # also between two keys
        assert echoes(fd)


@not_windows
@pytest.mark.parametrize("closed_first", [0, 1])
def test_the_last_of_two_readers_restores_the_terminal(monkeypatch, closed_first):
    with terminal_stdin(monkeypatch) as master:
        fd = sys.stdin.fileno()
        readers = [KeyboardInputSourceReader(), KeyboardInputSourceReader()]
        for reader in readers:
            reader.open()
        wait_until(lambda: g._GetchUnix._raw_mode_holders.get(fd, [0])[0] == 2)
        first, last = readers[closed_first], readers[1 - closed_first]
        first.close()
        assert not echoes(fd)
        os.write(master, b"x")
        wait_until(lambda: characters(last) == ["x"])
        last.close()
        assert echoes(fd)


@not_windows
def test_two_readers_can_be_closed_whoever_took_the_keys(monkeypatch):
    with terminal_stdin(monkeypatch) as master:
        for _ in range(4):
            readers = [KeyboardInputSourceReader(), KeyboardInputSourceReader()]
            for reader in readers:
                reader.open()
            fd = sys.stdin.fileno()
            wait_until(lambda: g._GetchUnix._raw_mode_holders.get(fd, [0])[0] == 2)
            time.sleep(0.02)  # both wait for a key now
            for n_keys in range(1, 4):
                os.write(master, b"x")
                wait_until(lambda: sum(len(r.data) for r in readers) == n_keys)
            closing = [threading.Thread(target=r.close, daemon=True) for r in readers]
            for thread in closing:
                thread.start()
            for thread in closing:
                thread.join(PATIENCE_S)
            waiting = any(thread.is_alive() for thread in closing)
            if waiting:  # let them end, or the terminal could not be closed either
                os.write(master, b"xxxx")
            assert not waiting, "close() waits for one more key"


@not_windows
def test_two_readers_do_not_split_a_character(monkeypatch):
    with terminal_stdin(monkeypatch) as master:
        readers = [KeyboardInputSourceReader(), KeyboardInputSourceReader()]
        for reader in readers:
            reader.open()
        fd = sys.stdin.fileno()
        wait_until(lambda: g._GetchUnix._raw_mode_holders.get(fd, [0])[0] == 2)
        keys = "é€x" * 10
        for n_keys, key in enumerate(keys, 1):
            os.write(master, key.encode())
            wait_until(lambda: sum(len(r.data) for r in readers) == n_keys)
        for reader in readers:
            assert reader.is_alive()
            reader.close()
        assert sorted("".join(characters(readers[0]) + characters(readers[1]))) == (
            sorted(keys)
        )


@not_windows
def test_non_blocking_leaves_the_mode_of_an_open_reader_alone(monkeypatch):
    import tty

    with terminal_stdin(monkeypatch):
        with KeyboardInputSourceReader():
            wait_until(lambda: not echoes(sys.stdin.fileno()))
            changes = []
            monkeypatch.setattr(tty, "setcbreak", lambda *args: changes.append(args))
            assert g._Getch(False).non_blocking() is None
            assert changes == []


@not_windows
def test_a_reader_opened_during_non_blocking_restores_the_terminal(monkeypatch):
    with terminal_stdin(monkeypatch):
        fd = sys.stdin.fileno()
        reader = KeyboardInputSourceReader()
        getch = g._Getch(False)

        def opening_a_reader(timeout):
            reader.open()
            time.sleep(0.1)  # its thread gets as far as it can

        monkeypatch.setattr(getch.impl, "_wait_for_char", opening_a_reader)
        getch.non_blocking()
        wait_until(lambda: not echoes(fd))
        reader.close()
        assert echoes(fd)


@pytest.fixture
def windows_console(monkeypatch):
    """A pretended ``msvcrt``, to which keys are given by appending to the list."""
    keys = []
    msvcrt = types.ModuleType("msvcrt")
    msvcrt.kbhit = lambda: bool(keys)
    msvcrt.getwch = lambda: keys.pop(0)
    msvcrt.getch = lambda: keys.pop(0).encode()
    monkeypatch.setitem(sys.modules, "msvcrt", msvcrt)
    return keys


def test_windows_gives_text(windows_console):
    windows_console.extend("\x1bé")
    getch = g._Getch(True)
    assert getch.blocking() == "\x1b"
    assert getch.non_blocking() == "é"
    assert getch.non_blocking() is None


def test_the_reader_reads_a_windows_console(windows_console):
    with KeyboardInputSourceReader() as reader:
        windows_console.append("a")
        wait_until(lambda: len(reader.data) == 1)
        assert characters(reader) == ["a"]
    assert not reader.is_alive()
