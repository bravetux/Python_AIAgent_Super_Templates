"""Stub agent factories used by the test fixtures."""


def build_a():
    def run(text: str) -> str:
        return f"A({text})"
    return run


def build_b():
    def run(text: str) -> str:
        return f"B({text})"
    return run


def build_z():
    def run(text: str) -> str:
        return f"Z[{text}]"
    return run
