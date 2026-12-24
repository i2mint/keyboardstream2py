"""keyboard strokes input reader"""

from collections import deque
import operator
import threading
import time
from typing import Any

from stream2py import SourceReader
from stream2py.utility.typing_hints import ComparableType

from keyboardstream2py.getch import _Getch


_ITEMGETTER_0 = operator.itemgetter(0)

# How long the reading thread waits for a key before it looks at the stop flag again, so
# also about the longest that `close()` takes.
_KEY_WAIT_S = 0.05


class KeyboardInputSourceReader(SourceReader, threading.Thread):
    """The keys pressed in a terminal, as ``(index, timestamp, character)`` items.

    ``open()`` starts a thread that takes the keys, and ``close()`` stops it and waits for
    it, so no key pressed after ``close()`` is taken. A reader can be opened again.

    When stdin is a pipe or a file, its characters are read, and the thread stops at the
    end of it: ``read()`` then gives ``None``, and iterating ends. When stdin is neither (a
    notebook), ``open()`` raises :class:`keyboardstream2py.getch.NotATerminalError`. On
    Windows, the console is read whatever stdin is.
    """

    def __init__(self):
        threading.Thread.__init__(self, daemon=True)
        self.data = deque()
        self.stop_event = threading.Event()
        self.bt = None
        self.index = 0
        self._keyboard = None  # where the keys are read from, chosen by `open()`
        self._worker = None  # the thread of the last `open()`

    def open(self):
        self._stop_reading()  # opened twice: two threads would share the keys
        self._keyboard = _Getch._choose(is_blocking=True)
        self.data.clear()
        self.stop_event.clear()
        self.bt = self.get_timestamp()
        self.index = 0
        # A thread can be started only once, so a reader that can be opened again cannot
        # be the thread that reads.
        self._worker = threading.Thread(
            target=self.run, daemon=True, name=f"{self.name}-worker"
        )
        self._worker.start()

    def read(self):
        """Returns one data item

        :return: (index, timestamp, character)
        """
        if len(self.data):
            return self.data.popleft()

    def __iter__(self):
        """Iterate over the items, until the input ends or the reader is closed."""
        while True:
            is_reading = self.is_alive()  # asked before read(), so as to miss no item
            data = self.read()
            if data is not None:
                yield data
            elif is_reading:
                time.sleep(self._sleep_time_on_iter_none_s)
            else:
                return

    def close(self):
        self._stop_reading()

    def _stop_reading(self):
        self.stop_event.set()
        if self.is_alive() and threading.current_thread() not in (self, self._worker):
            self.join()

    def start(self) -> None:
        """Read in the thread that the reader itself is, for once. Rather use ``open()``."""
        if self._worker is not None:  # or two threads would share the keys
            raise RuntimeError("Not to be started after open(), which can be repeated")
        super().start()

    def is_alive(self) -> bool:
        """Whether keys are being read, in whichever thread."""
        if self._worker is not None:
            return self._worker.is_alive()
        return super().is_alive()

    def join(self, timeout=None) -> None:
        """Wait for the thread that reads the keys to finish."""
        if self._worker is not None:
            return self._worker.join(timeout)
        return super().join(timeout)

    @property
    def info(self) -> dict:
        return {"bt": self.bt}

    def key(self, data: Any) -> ComparableType:
        """

        :param data: (index, timestamp, character)
        :return: index
        """
        return _ITEMGETTER_0(data)

    def run(self):
        keyboard = self._keyboard or _Getch._choose(is_blocking=True)
        try:
            with keyboard._keys_unprocessed():
                while not self.stop_event.is_set():
                    ch = keyboard._wait_for_char(_KEY_WAIT_S)
                    if ch is None:  # no key yet
                        continue
                    if ch == "":  # the end of a pipe or a file
                        break
                    self.data.append(
                        (self.index, self.get_timestamp(), ch)
                    )  # (index, timestamp, character)
                    self.index += 1
        except Exception:
            self.stop_event.set()
            raise


if __name__ == "__main__":
    with KeyboardInputSourceReader() as source:
        print("getch! Press any key! Esc to quit!", end="\n\r")
        for index, timestamp, char in source:
            print(f"{timestamp}: {char}", end="\n\r")

            if char == "\x1b":  # ESC key
                break
