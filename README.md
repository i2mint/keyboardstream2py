
# keyboardstream2py
stream2py interface for keyboard inputs


To install:	```pip install keyboardstream2py```


The keys pressed in a terminal, as `(index, timestamp, character)` items:

```python
from keyboardstream2py import KeyboardInputSourceReader

with KeyboardInputSourceReader() as source:
    for index, timestamp, char in source:
        print(f"{timestamp}: {char!r}", end="\r\n")  # the terminal is in raw mode
        if char == "\x1b":  # the Esc key
            break
```

A reader can be opened again after it was closed. If stdin is a pipe or a file, its characters are read until it ends, and so does the loop. In a notebook, which has no terminal, `open()` raises `NotATerminalError`. (On Windows, the console is read whatever stdin is.)
