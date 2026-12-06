"""The util to capture keyboard strokes"""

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
    - stdin is a pipe or a file: its characters, read as they come (no terminal modes);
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


class _GetchStream:
    """Reads characters from a stdin that is a pipe or a file (no terminal to configure)."""

    def __init__(self, is_blocking):
        self._getch = self.blocking if is_blocking is True else self.non_blocking

    def blocking(self):
        import sys

        return sys.stdin.read(1)

    def non_blocking(self):
        import select, sys

        if select.select([sys.stdin], [], [], 0)[0]:
            return sys.stdin.read(1) or None
        return None

    def restore_settings(self):
        pass

    def __call__(self):
        return self._getch()


class _GetchUnix:
    def __init__(self, is_blocking):
        import tty, sys, termios

        self.fd = sys.stdin.fileno()
        self.old_settings = termios.tcgetattr(self.fd)
        if is_blocking is True:
            self._getch = self.blocking
        else:
            self._getch = self.non_blocking

    def blocking(self):
        import sys, tty, termios

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(sys.stdin.fileno())
            ch = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        return ch

    def non_blocking(self):
        import sys, tty, termios

        old_settings = termios.tcgetattr(sys.stdin)
        ch = None
        try:
            tty.setcbreak(sys.stdin.fileno())
            if self._is_data():
                ch = sys.stdin.read(1)
        finally:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
        return ch

    def restore_settings(self):
        import sys, tty, termios

        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.old_settings)

    @staticmethod
    def _is_data():
        import select, sys

        return select.select([sys.stdin], [], [], 0) == ([sys.stdin], [], [])

    def __call__(self):
        return self._getch()


class _GetchWindows:
    def __init__(self, is_blocking):
        import msvcrt

        if is_blocking is True:
            self._getch = self.blocking
        else:
            self._getch = self.non_blocking

    def blocking(self):
        import msvcrt

        return msvcrt.getch()

    def non_blocking(self):
        import msvcrt

        if msvcrt.kbhit():
            return msvcrt.getch()

    def restore_settings(self):
        pass

    def __call__(self):
        return self._getch()


getch = _Getch()


def smoke_test_getch():
    import sys

    def getch_loop(is_blocking=True):
        print(
            f"{'Blocking' if is_blocking is True else 'Non-blocking'} "
            "getch! Press any key! Esc to quit!"
        )
        i = 0
        getch_func = getch.blocking if is_blocking is True else getch.non_blocking
        while True:
            char = getch_func()
            if char or i % 15000 == 0:
                print(f"{i}: {char}")

            if char == "\x1b":  # ESC key
                break
            i += 1

    getch_file, *args = sys.argv

    print(
        "Getch! Echo key press usage:\n"
        f"Blocking mode: python {getch_file}\n"
        f"Non-blocking mode: python {getch_file} False\n"
    )

    getch_loop(is_blocking=False if len(args) and args[0] == "False" else True)
