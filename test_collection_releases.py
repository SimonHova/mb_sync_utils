import unittest
from unittest.mock import Mock

from collection_releases import find_missing_releases


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.releases = [{'id': str(i)} for i in range(101)]
        self.mb = Mock()
        self.mb.get_releases_in_collection.side_effect = self.page
        self.amp = Mock()
        self.amp.advanced_search.side_effect = lambda rules: (
            [] if rules[0][2] in ('0', '100') else ['match']
        )

    def page(self, collection, limit, offset):
        return {'collection': {
            'release-count': len(self.releases),
            'release-list': self.releases[offset:offset + limit],
        }}

    def test_first_and_last_missing_across_page_boundary(self):
        missing = find_missing_releases(self.mb, self.amp, 'collection')
        self.assertEqual(missing, ['0', '100'])
        self.assertEqual(self.amp.advanced_search.call_count, 101)
        self.mb.remove_releases_from_collection.assert_not_called()

    def test_resume_after_first_page_and_handle_short_pages(self):
        self.mb.get_releases_in_collection.side_effect = (
            lambda collection, limit, offset: self.page(collection, 7, offset)
        )
        missing = find_missing_releases(self.mb, self.amp, 'collection', limit=50, offset=50)
        self.assertEqual(missing, ['100'])
        self.assertEqual(self.amp.advanced_search.call_count, 51)

    def test_incomplete_last_page_does_not_return_partial_removals(self):
        self.mb.get_releases_in_collection.side_effect = [
            self.page('collection', 100, 0),
            {'collection': {'release-count': 101, 'release-list': []}},
        ]
        with self.assertRaises(ValueError):
            find_missing_releases(self.mb, self.amp, 'collection')

    def test_failed_search_is_not_an_empty_match(self):
        self.amp.advanced_search.side_effect = [[], False]
        with self.assertRaises(RuntimeError):
            find_missing_releases(self.mb, self.amp, 'collection')
