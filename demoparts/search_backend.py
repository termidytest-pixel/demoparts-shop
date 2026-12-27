"""Whoosh search with correct paging.

Haystack turns the requested range into a Whoosh page number, which is wrong
when the last page is shorter than the rest: with 31 parts, page 2 repeated
parts from page 1 and others were never listed. Here we fetch everything up to
the end of the range and cut off the start ourselves.
"""
from haystack.backends.whoosh_backend import WhooshEngine, WhooshSearchBackend


class PagedWhooshSearchBackend(WhooshSearchBackend):
    def search(self, query_string, start_offset=0, end_offset=None, **kwargs):
        found = super().search(
            query_string, start_offset=0, end_offset=end_offset, **kwargs)
        found['results'] = found['results'][start_offset or 0:]
        return found


class PagedWhooshEngine(WhooshEngine):
    backend = PagedWhooshSearchBackend
