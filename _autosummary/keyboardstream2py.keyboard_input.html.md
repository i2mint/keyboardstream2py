# keyboardstream2py.keyboard_input

keyboard strokes input reader

### Classes

| [`KeyboardInputSourceReader`](#keyboardstream2py.keyboard_input.KeyboardInputSourceReader)()   | The keys pressed in a terminal, as `(index, timestamp, character)` items.   |
|--------------------------------------------------------------------------------|-----------------------------------------------------------------------------|

### *class* keyboardstream2py.keyboard_input.KeyboardInputSourceReader

Bases: `SourceReader`, [`Thread`](https://docs.python.org/3/library/threading.html#threading.Thread)

The keys pressed in a terminal, as `(index, timestamp, character)` items.

`open()` starts a thread that takes the keys, and `close()` stops it and waits for
it, so no key pressed after `close()` is taken. A reader can be opened again.

When stdin is a pipe or a file, its characters are read, and the thread stops at the
end of it: `read()` then gives `None`, and iterating ends. When stdin is neither (a
notebook), `open()` raises [`keyboardstream2py.getch.NotATerminalError`](keyboardstream2py.getch.html.md#keyboardstream2py.getch.NotATerminalError). On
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
