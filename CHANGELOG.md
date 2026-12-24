# Changelog

## 0.1.6

- `KeyboardInputSourceReader` can be opened again after `close()`, and `close()` waits for the reading thread, so a key pressed later is no longer taken.
- Reading a pipe or a file stops at its end. Before, the reader added empty items without limit. `getch.blocking()` still returns `""` there.
- `open()` raises `NotATerminalError` when stdin is neither a terminal nor a file. Before, the error was raised in the thread and `read()` gave `None` for ever.
- `getch.non_blocking()` gives every waiting key, one per call. On a terminal it used to discard the keys pressed between two calls.
- Characters that `input()` or `sys.stdin` had already taken from a pipe are no longer seen by `getch`, which now reads the file number.
- On Windows, keys are text (`str`), as elsewhere, not `bytes`.
- `smoke_test_getch` moved out of `keyboardstream2py.getch`: run `python -m keyboardstream2py.tests.try_getch`.
