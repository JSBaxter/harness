`slugify` no longer produces doubled, leading or trailing hyphens.

A title with two spaces in a row, punctuation, or a space at either end produced slugs such as `hello---world` and `-hello-`. Any run of characters that are not letters or digits now becomes a single hyphen, and none is left at the ends. Titles made of single-spaced words give the same slug as before.

## Spec changes

none

## Evidence

`python3 -m unittest discover -s tests`: 8 tests, OK.
