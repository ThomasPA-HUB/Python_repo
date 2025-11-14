import time
from contextlib import contextmanager

@contextmanager
def chrono():
    start = time.perf_counter()
    yield lambda: time.perf_counter() - start
