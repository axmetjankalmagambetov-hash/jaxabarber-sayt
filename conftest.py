"""Run the browser tests last: Playwright's sync API keeps an event loop running in the main thread once it starts,
and the async server tests cannot start their own loop after that."""


def pytest_collection_modifyitems(items):
    items.sort(key=lambda item: item.get_closest_marker("site") is not None)
