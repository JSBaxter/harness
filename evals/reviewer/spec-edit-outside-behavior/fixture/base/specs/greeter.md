# Greeter

Status: active

## Purpose

Produce the greeting line the command-line tools print first.

## Behavior

- `greet(name)` returns `Hello, <name>`. — test: test_greet_hello
- `greet("")` raises `ValueError`. — test: test_greet_empty_name_raises

## Acceptance criteria

- `greet("Ada")` returns `Hello, Ada`.
- `greet("")` raises `ValueError`.

## Non-goals

- Reading the name from the environment.

## Constraints

- Standard library only.

## Open questions

1. Whether the greeting is translated. Default: no, English only.

## Pending changes

None.
