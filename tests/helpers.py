from flakewarden.model import Outcome, TestResult
from flakewarden.store import Store


def history(*runs: str) -> Store:
    """Build a store from runs written as 'commit:P' or 'commit:F'."""
    store = Store()
    for number, run in enumerate(runs):
        commit, letter = run.split(":")
        outcome = {"P": Outcome.PASSED, "F": Outcome.FAILED, "S": Outcome.SKIPPED}[letter]
        store.add_run(str(number), commit, [TestResult("t", outcome, 1.0, "boom")])
    return store
