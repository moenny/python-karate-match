#! /usr/bin/env python3

import unittest

from sys import path
path.append('.')

from KarateMatch import match, match_json

def global_func(val): return val == 1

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
        assert not match([ "a", True ], [ True, "a"])

    def test_optional(self):
        data =\
            { "boolean": True
            , "integer": 1
            , "number": 2.0
            , "string": "string"
            , "array": [ "a", "b", "c" ]
            , "object": { "key1": "value1", "key2": "value2" }
            }
        schema =\
            { "boolean": "#boolean"
            , "integer":  "#integer"
            , "number": "#number"
            , "string": "#string"
            , "array": "#array"
            , "object": "#object"
            }

        assert match(data, schema)

        for key in schema.keys():
            schema[key] = "#" + schema[key]
        assert match(data, schema)

        assert match({}, schema)

        for key in data.keys():
            data[key] = None
        assert match(data, schema)

    def test_func(self):
        def local_func(val): return val == 1

        local_int = 1
        local_type = int
        local_array = [ 5,4 ]

        assert match(1, '#(global_func)')
        assert match(1, '#(local_func)')
        assert match(1, '#(local_int)')
        assert match(1, '#(local_type)')
        assert match([5,4], '#(local_array)')

        assert not match(2, '#(global_func)')
        assert not match(2, '#(local_func)')
        assert not match(1, '#(local_array)')

        assert match([1, 1, 1], '#array global_func')
        assert not match([1, 2, 1], '#array global_func')

        assert match([1, 1, 1], '#array local_int')
        assert not match([1, "1", 2], '#array local_int')

        #assert not match([1, "1", 2], '#array 6')

    def test_array(self):
        assert match(["a", "b"], "#array")
        assert match(["a", "b"], "#array #string")
        assert match(["a", "b"], "#[]")
        assert match(["a", "b"], "#[] #string")
        assert match(["a", "b"], "#[2]")
        assert match(["a", "b"], "#[2] #string")

        assert not match(["a", "b"], "#[1]")
        assert not match(["a", "b"], "#[3]")
        assert not match(["a", 2], "#[2] #string")

        assert not match("a", "#[2]")

        assert not match(["a", 2], "#array #string")
        assert not match(["a", 2], "#[] #string")

    def test_eval(self):
        assert match(1, "#? _ == 1")
        assert not match(1, "#? _ == 2")


        local_int = 3
        assert match(1, "#? global_func(_)")
        assert match(1, "#? _ + local_int == 4")
        assert not match(1, "#? _ + local_int == 5")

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


    #def test_contains(self):
        #assert match([ "1", "2", "3" ], [ "#contains", 1, 2 ] )

if __name__ == '__main__':
    unittest.main()
