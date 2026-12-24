"""The util to capture keyboard strokes"""

import threading
import weakref
from contextlib import contextmanager

__all__ = ["getch", "NotATerminalError"]


class NotATerminalError(RuntimeError):
    """Keyboard capture was asked for where stdin cannot provide it."""


def _stdin_fileno():
    """The file descriptor of ``sys.stdin``, or ``None`` when it has none (a notebook or
    IDE console replaces it with an object that is not backed by a file)."""
    import sys

    try:
        return sys.stdin.fileno()
    except (
        AttributeError,
        ValueError,
        OSError,
    ):  # io.UnsupportedOperation is an OSError
        return None


class _Getch:
    """
    Gets a single character from standard input.  Does not echo to the screen.

    The implementation is chosen on first use, not on import, so that importing this
    module works anywhere (a notebook, an IDE console, a documentation build):

    - Windows: ``msvcrt``;
    - a terminal: ``termios`` (raw or cbreak mode);
    - stdin is a pipe or a file: its characters, read as they come (no terminal modes),
      then ``""`` at its end;
    - stdin is not backed by a file (a notebook): :class:`NotATerminalError`, saying so.
    """

    def __init__(self, is_blocking=True):
        self._is_blocking = is_blocking
        self._impl = None

    @property
    def impl(self):
        if self._impl is None:
            self._impl = self._choose(self._is_blocking)
        return self._impl

    @staticmethod
    def _choose(is_blocking):
        try:
            return _GetchWindows(is_blocking)
        except (ImportError, ModuleNotFoundError):
            pass
        import sys

        if _stdin_fileno() is None:
            raise NotATerminalError(
                "Keyboard capture needs a terminal, and stdin here is not backed by a "
                "file (a notebook or an IDE console?). Run it in a terminal."
            )
        if sys.stdin.isatty():
            return _GetchUnix(is_blocking)
        return _GetchStream(is_blocking)

    def __getattr__(self, attr):
        if attr.startswith("_"):  # not ours to resolve (copy, pickle, introspection)
            raise AttributeError(attr)
        return getattr(self.impl, attr)

    def __call__(self):
        return self.impl()


class _GetchPosix:
    """What reading a pipe and reading a terminal have in common: the file number of
    stdin, waited on with ``select`` and read with ``os.read``.

    ``sys.stdin.read`` is not used, because it takes all the waiting characters into
    Python's own buffer, where ``select`` does not see them. The other side of this:
    what the program already took in through ``input()`` or ``sys.stdin`` is not seen here.
    """

    # One key wakes everyone who waits for it, and only one gets it: the others must go back
    # to waiting, not on to a read that only the next key would end.
    _read_lock = threading.Lock()

    # By stdin, and shared, since the bytes of one character may go to several readers
    _decoders = weakref.WeakKeyDictionary()

    def __init__(self, is_blocking):
        self._getch = self.blocking if is_blocking is True else self.non_blocking

    @contextmanager
    def _keys_unprocessed(self):
        """While in this context, keys arrive one by one and are not echoed."""
        yield

    def _decode(self, data):
        """The character that ``data`` completes, or ``""`` when more bytes must come."""
        import codecs, sys

        decoder = self._decoders.get(sys.stdin)
        if decoder is None:
            decoder = self._decoders[sys.stdin] = codecs.getincrementaldecoder(
                getattr(sys.stdin, "encoding", None) or "utf-8"
            )(getattr(sys.stdin, "errors", None) or "strict")
        try:
            return decoder.decode(data, final=not data)
        except UnicodeDecodeError:
            decoder.reset()  # or the bad bytes would spoil every later character
            raise

    def _wait_for_char(self, timeout=None):
        """The next character, ``""`` at the end of the input, or ``None`` when no whole
        character came within ``timeout`` seconds (``None``: wait for as long as it takes)."""
        import os, select, sys

        fd = sys.stdin.fileno()
        while select.select([fd], [], [], timeout)[0]:
            with self._read_lock:
                if not select.select([fd], [], [], 0)[0]:
                    continue  # another reader took it
                data = os.read(fd, 1)  # one byte: the rest stays where select sees it
                char = self._decode(data)
            if char or not data:
                return char
        return None

    def __call__(self):
        return self._getch()


class _GetchStream(_GetchPosix):
    """Reads characters from a stdin that is a pipe or a file (no terminal to configure).

    A pipe or a file ends: from then on ``blocking`` returns ``""`` at once, every time,
    so a loop over it must stop there. ``non_blocking`` returns ``None``, as it does when
    nothing is waiting.
    """

    def blocking(self):
        return self._wait_for_char()

    def non_blocking(self):
        return self._wait_for_char(timeout=0) or None

    def restore_settings(self):
        pass


class _GetchUnix(_GetchPosix):
    """Reads keys from a terminal.

    The keys that edit a line (Backspace, Ctrl-U and the like) reach ``blocking`` only:
    between two calls of ``non_blocking``, the terminal is back to editing lines itself.
    """

    # Who holds a terminal in raw mode, by file number: [how many, the settings before the
    # first]. The last one out restores them, in whatever order they leave.
    _raw_mode_holders = {}
    _raw_mode_lock = threading.Lock()

    def __init__(self, is_blocking):
        import sys, termios

        super().__init__(is_blocking)
        self.fd = sys.stdin.fileno()
        self.old_settings = termios.tcgetattr(self.fd)

    @contextmanager
    def _keys_unprocessed(self):
        import sys, termios, tty

        fd = sys.stdin.fileno()
        with self._raw_mode_lock:
            if fd not in self._raw_mode_holders:
                old_settings = termios.tcgetattr(fd)
                # TCSADRAIN and not the default TCSAFLUSH, which throws away waiting keys
                tty.setraw(fd, termios.TCSADRAIN)
                self._raw_mode_holders[fd] = [0, old_settings]
            self._raw_mode_holders[fd][0] += 1
        try:
            yield
        finally:
            with self._raw_mode_lock:
                self._raw_mode_holders[fd][0] -= 1
                if not self._raw_mode_holders[fd][0]:
                    _, old_settings = self._raw_mode_holders.pop(fd)
                    termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

    def blocking(self):
        with self._keys_unprocessed():
            return self._wait_for_char()

    def non_blocking(self):
        import sys, termios, tty

        fd = sys.stdin.fileno()
        # The lock is held to the end, so that no reader starts from, or ends in, our settings
        with self._raw_mode_lock:
            if fd in self._raw_mode_holders:
                return self._wait_for_char(timeout=0) or None
            old_settings = termios.tcgetattr(fd)
            try:
                # TCSADRAIN, as above, to keep the waiting keys
                tty.setcbreak(fd, termios.TCSADRAIN)
                return self._wait_for_char(timeout=0) or None
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

    def restore_settings(self):
        import sys, termios

        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.old_settings)


class _GetchWindows:
    """Reads keys from the Windows console, as text (``getwch``, not the bytes of ``getch``)."""

    _poll_interval_s = 0.01

    def __init__(self, is_blocking):
        import msvcrt

        if is_blocking is True:
            self._getch = self.blocking
        else:
            self._getch = self.non_blocking

    @contextmanager
    def _keys_unprocessed(self):
        yield  # the console functions of msvcrt neither echo nor wait for Enter

    def _wait_for_char(self, timeout):
        """The next character, or ``None`` when none came within ``timeout`` seconds."""
        import time

        deadline = time.monotonic() + timeout
        while (char := self.non_blocking()) is None and time.monotonic() < deadline:
            time.sleep(self._poll_interval_s)
        return char

    def blocking(self):
        import msvcrt

        return msvcrt.getwch()

    def non_blocking(self):
        import msvcrt

        if msvcrt.kbhit():
            return msvcrt.getwch()

    def restore_settings(self):
        pass

    def __call__(self):
        return self._getch()


getch = _Getch()
