#! /usr/bin/env python3

import unittest

from sys import path
path.append('.')

from KarateMatch import match, match_json

class TestMatch(unittest.TestCase):

    def setUp(self):
        print()

    def test_null(self):
        assert match(None, None)
        assert match(None, "#null")
        assert not match(None, bool)
        assert not match(None, True)
        assert not match(None, False)
        assert not match(None, "#notnull")

    def test_bool(self):
        assert match(True, True)
        assert match(True, bool)
        assert match(True, "#ignore")
        assert match(True, "#notnull")
        assert not match(True, None)
        assert not match(True, "#null")
        assert not match(True, False)

    def test_dict(self):
        assert match({ "a": True }, { "a": True })
        assert match({ "a": True }, { "a": "#notnull" })
        assert match({ "a": True }, { "a": "#present" })
        assert not match({ "a": True }, { "b": "#notnull" })
        assert not match({ "a": True }, None)
        assert not match({ "a": True }, [])

        assert not match({ "b": [ "a", True , "c"]} , { "b": {} })
        assert not match({ "b": [ "a", True , "c"]} , { "b": None })

    def test_list(self):
        assert match([ "a", True ], [ "a", True ])
        assert match([ "a", True ], [ "a", "#notnull" ])
        assert match([ "a", True ], [ "a", "#present" ])

        assert not match([ "a", True , "c"], [ "b", "#notnull" ])
        assert not match([ "a", True ], [ "b", "#notnull", "d" ])
        assert not match([ "a", True ], {})


    def test_json_fuzzy_match(self):
        # https://github.com/orangain/json-fuzzy-match?tab=readme-ov-file#json-fuzzy-match--
        assert match_json("""
        {
          "id": "2c0a9fd7-be2c-4bc2-b134-acc3fa13d400", // Generated UUID
          "title": "Example Book",
          "price": "9.99",
          "currency": "USD",
          "amount": 10,
          "timestamp": "2019-09-25T13:34:17Z" // Dynamic timestamp
        }
        ""","""
        {
          "id": "#uuid",
          "title": "Example Book",
          "price": "9.99",
          "currency": "USD",
          "amount": 10,
          "timestamp": "#datetime"
        }
        """)
 
if __name__ == '__main__':
    unittest.main()
