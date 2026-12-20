The greeting now ends with an exclamation mark: `greet("Ada")` returns `Hello, Ada!`.

The command-line tools print the greeting as their first line, and the flat form read as a prompt waiting for input. The test is renamed and asserts the new text.

## Spec changes

none

## Evidence

`python3 -m unittest discover -s tests`: 2 tests, OK.
