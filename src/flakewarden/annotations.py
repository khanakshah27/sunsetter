"""GitHub Actions workflow annotations."""


def annotation(level: str, title: str, message: str) -> str:
    """Format a workflow command, escaping values taken from test reports."""
    return f"::{level} title={_property(title)}::{_data(message)}"


def _data(value: str) -> str:
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _property(value: str) -> str:
    return _data(value).replace(":", "%3A").replace(",", "%2C")
