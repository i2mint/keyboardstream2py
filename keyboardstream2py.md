> built 2026-12-24 10:31 UTC from 109bb50 (master) · keyboardstream2py 0.1.5. Details: build_info.json

# index.html.md

# keyboardstream2py

stream2py interface for keyboard inputs

To install:	`pip install keyboardstream2py`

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


# api.html.md

# API reference

| [`keyboardstream2py`](_autosummary/keyboardstream2py.html.md#module-keyboardstream2py)   | Keyboard input stream2py interface   |
|-----------------------------------------------------------------------------------------------|--------------------------------------|


# _autosummary/keyboardstream2py.html.md

# keyboardstream2py

Keyboard input stream2py interface

### Modules

| [`getch`](_autosummary/keyboardstream2py.getch.html.md#module-keyboardstream2py.getch)                   | The util to capture keyboard strokes   |
|---------------------------------------------------------------------------------------------------------|----------------------------------------|
| [`keyboard_input`](_autosummary/keyboardstream2py.keyboard_input.html.md#module-keyboardstream2py.keyboard_input) | keyboard strokes input reader          |


# _autosummary/keyboardstream2py.getch.html.md

# keyboardstream2py.getch

The util to capture keyboard strokes

### Exceptions

| [`NotATerminalError`](_autosummary/keyboardstream2py.getch.html.md#keyboardstream2py.getch.NotATerminalError)   | Keyboard capture was asked for where stdin cannot provide it.   |
|----------------------------------------------------------------------|-----------------------------------------------------------------|

### *exception* keyboardstream2py.getch.NotATerminalError

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

Keyboard capture was asked for where stdin cannot provide it.


# _autosummary/keyboardstream2py.keyboard_input.html.md

# keyboardstream2py.keyboard_input

keyboard strokes input reader

### Classes

| [`KeyboardInputSourceReader`](_autosummary/keyboardstream2py.keyboard_input.html.md#keyboardstream2py.keyboard_input.KeyboardInputSourceReader)()   | The keys pressed in a terminal, as `(index, timestamp, character)` items.   |
|--------------------------------------------------------------------------------|-----------------------------------------------------------------------------|

### *class* keyboardstream2py.keyboard_input.KeyboardInputSourceReader

Bases: `SourceReader`, [`Thread`](https://docs.python.org/3/library/threading.html#threading.Thread)

The keys pressed in a terminal, as `(index, timestamp, character)` items.

`open()` starts a thread that takes the keys, and `close()` stops it and waits for
it, so no key pressed after `close()` is taken. A reader can be opened again.

When stdin is a pipe or a file, its characters are read, and the thread stops at the
end of it: `read()` then gives `None`, and iterating ends. When stdin is neither (a
notebook), `open()` raises [`keyboardstream2py.getch.NotATerminalError`](_autosummary/keyboardstream2py.getch.html.md#keyboardstream2py.getch.NotATerminalError). On
Windows, the console is read whatever stdin is.

#### close()

Close and clean up source reader.
Will be called when StreamBuffer stops or if an exception is raised during read and append
loop.

#### *property* info *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)*

A dict with important source info. Default can be init_kwargs and open timestamp.

This info will be available in BufferReader after SourceReader has opened but any changes
made between open and close are not guaranteed to be visible. Any continuous status updates
should be included with read data instead.

* **Returns:**
  dict

#### is_alive()

Whether keys are being read, in whichever thread.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### join(timeout=None)

Wait for the thread that reads the keys to finish.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### key(data)

* **Parameters:**
  **data** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – (index, timestamp, character)
* **Return type:**
  `ComparableType`
* **Returns:**
  index

#### open()

Set up source to be read and set some source info affected by open time like the time of
open. Will be called in StreamBuffer immediately before first read.

#### read()

Returns one data item

* **Returns:**
  (index, timestamp, character)

#### run()

Method representing the thread’s activity.

You may override this method in a subclass. The standard run() method
invokes the callable object passed to the object’s constructor as the
target argument, if any, with sequential and keyword arguments taken
from the args and kwargs arguments, respectively.

#### start()

Read in the thread that the reader itself is, for once. Rather use `open()`.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-24 10:31 UTC** from commit 109bb50 on branch master, for **keyboardstream2py 0.1.5** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.1.5) is behind the latest release on PyPI (0.1.6): `pip install keyboardstream2py` gives newer code than these docs describe.

## Source

|                     |                                             |
|---------------------|---------------------------------------------|
| Commit              | 109bb509cf74e7ef124eaa5ef3d0e73512e9b45c    |
| Branch              | master                                      |
| Tags at this commit | none                                        |
| Working tree        | clean                                       |
| Remote              | https://github.com/i2mint/keyboardstream2py |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/keyboardstream2py                                                      |
| Run          | 51565901266                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 109bb509cf74e7ef124eaa5ef3d0e73512e9b45c (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                             |
|---------------|-----------------------------|
| theme         | auto (Sphinx theme shibuya) |
| accent        | #5a479a                     |
| api_generator | autosummary                 |
| ignore        | tests/, scrap/, examples/   |
| agent_outputs | true                        |
| aggregates    | md                          |
| ai_artifacts  | true                        |

## Package on PyPI

Latest release: 0.1.6, newer than the documented version (0.1.5).

## Reproduce

```bash
git clone https://github.com/i2mint/keyboardstream2py && cd keyboardstream2py
git checkout 109bb509cf74e7ef124eaa5ef3d0e73512e9b45c
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


