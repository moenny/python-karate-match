import unittest

from sys import path
path.append('.')

#import KarateMatch
from KarateMatch import match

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

 
if __name__ == '__main__':
    unittest.main()
