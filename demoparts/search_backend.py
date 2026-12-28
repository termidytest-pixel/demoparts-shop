"""Whoosh search with correct paging.

Haystack turns the requested range into a Whoosh page number, which is wrong
when the last page is shorter than the rest: with 31 parts, page 2 repeated
parts from page 1 and others were never listed. Here we fetch everything up to
the end of the range and cut off the start ourselves.
"""
import tempfile
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from haystack import connections
from haystack.backends.whoosh_backend import WhooshEngine, WhooshSearchBackend


class PagedWhooshSearchBackend(WhooshSearchBackend):
    def search(self, query_string, start_offset=0, end_offset=None, **kwargs):
        found = super().search(
            query_string, start_offset=0, end_offset=end_offset, **kwargs)
        found['results'] = found['results'][start_offset or 0:]
        return found


class PagedWhooshEngine(WhooshEngine):
    backend = PagedWhooshSearchBackend


@contextmanager
def temporary_index():
    """Use an empty search index in a temporary folder, for a copy of the shop.

    Haystack reads HAYSTACK_CONNECTIONS once, at start, so override_settings()
    is not enough: change the live connection.
    """
    with tempfile.TemporaryDirectory() as folder:
        index = {
            **connections.connections_info['default'], 'PATH': Path(folder) / 'index'}
        try:
            with mock.patch.dict(connections.connections_info, default=index):
                connections.reload('default')
                yield
        finally:
            connections.reload('default')
