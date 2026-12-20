"""The greeting line the command-line tools print first (specs/greeter.md)."""


def greet(name):
    if not name:
        raise ValueError("name is empty")
    return "Hello, %s" % name
