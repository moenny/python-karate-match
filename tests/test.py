#! /usr/bin/env python3

import unittest

import copy
import inspect
import json5
from jsonpath_ng.parser import parse
#from jsonpath_ng.ext.parser import parse
from sys import path
path.append('.')

from KarateMatch import KarateMatch, match, match_json

# stolen from https://stackoverflow.com/questions/13520421/recursive-dotdict
class DotDict(dict):
    """
    a dictionary that supports dot notation
    as well as dictionary access notation
    usage: d = DotDict() or d = DotDict({'val1':'first'})
    set attributes: d.val2 = 'second' or d['val2'] = 'second'
    get attributes: d.val2 or d['val2']
    """
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__
    __delattr__ = dict.__delitem__

    def __init__(self, dct):
        for key, value in dct.items():
            if hasattr(value, 'keys'):
                value = DotDict(value)
            self[key] = value

class J(DotDict):
    def find(self, jpath):
        path = parse(jpath)
        elements = path.find(self)
        if len(elements) > 0:
            if path == elements[0].full_path:
                assert len(elements) == 1
                return elements[0].value
            else:
                return [ _.value for _ in elements ]
        else:
            return []

    @staticmethod
    def loads(str=None, **kwargs):
        if str is not None:
            return __class__(json5.loads(str))
        else:
            data = {}
            for k,v in kwargs.items():
                data[k] = json5.loads(v)
            return __class__(data)

def global_func(val): return val == 1

orig_match = match
def match(src, schema = None, **kwargs):
    print(f"# src={src}")
    print(f"#  schema={schema}")
    for k, v in inspect.currentframe().f_back.f_locals.items():
        locals()[k] = v
    orig_schema = copy.deepcopy(schema)
    rc = orig_match(src, schema, **kwargs)
    print(f"# rc: {rc}")
    assert schema == orig_schema

    return rc

    print("# NOT")
    rc2 = orig_match(src, schema, not_flag=True, **kwargs)
    print(f"# rc2: {rc2}")
    assert rc != rc2

    return rc


class TestMatch(unittest.TestCase):

    def setUp(self):
        print()

    def test_J(self):
        j = J.loads(cat =
        """
          {
            name: 'Billie',
            kittens: [
              { id: 23, name: 'Bob' },
              { id: 42, name: 'Wild' }
            ]
          }
        """)
        assert j.find("cat.kittens[*].id") == [ 23, 42 ]
        assert j.find("cat.kittens") == j.cat.kittens
        assert j.find("cat.name") == j.cat.name
        assert j.find("cat..name") == [ "Billie", "Bob", "Wild" ]
        assert j.find("none") == []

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

    def test_remove_if_null(self):
        # https://github.com/karatelabs/karate/tree/v1.5.1?tab=readme-ov-file#remove-if-null

#        return
        if False:
            data = J.loads("{ a: 'hello', b: null, c: null }")
            #json = J.loads("{ foo: '#(data.a)', bar: '#(data.b)', baz: '##(data.c)' }")
            json = { "foo": data.a, "bar": data.b, "baz": data.c }
            assert match(json, json5.loads("{ foo: 'hello', bar: null }"))
            #assert match(json5.loads("{ foo: 'hello', bar: null }"), json)


        dogSchema = { "id": '#string', "color": '#string' }
        schema = { "id": '#string', "name": '#string', "dog": '##(dogSchema)' }
        assert match({ "id": '123', "name": 'foo' }, schema)
        assert match({ "id": '123', "name": 'foo', "dog": dogSchema }, schema)

    def test_null_and_notpresent(self):
        # https://github.com/karatelabs/karate/tree/v1.5.1?tab=readme-ov-file#null-and-notpresent
        for marker in [ "##null", "##notnull", "#notpresent", "#ignore" ]:
            assert match({}, { "a": marker })

        for marker in [ "#null", "##null", "#present", "#ignore" ]:
            assert match({ "a": None }, { "a": marker })

        for marker in [ "#notnull", "##notnull", "#present", "#ignore" ]:
            assert match({ "a": 1 }, { "a": marker })

    def test_contains(self):
        #assert match([ "1", "2", "3" ], [ "#contains", 1, 2 ] )
        # https://github.com/karatelabs/karate/tree/v1.5.1?tab=readme-ov-file#matching-sub-sets-of-json-keys-and-arrays
        src = J.loads("{ bar: 1, baz: 'hello', ban: 'world' }")

        assert match(src, { None: "#contains", "bar": 1 })
        assert match(src, { None: "#contains", "baz": 'hello' })
        assert match(src, { None: "#contains", "bar": 1, "baz": 'hello' })
        assert not match(src, { "bar": 1, "baz": 'hello' })


        j = J.loads(cat =
        """
          {
            name: 'Billie',
            kittens: [
              { id: 23, name: 'Bob' },
              { id: 42, name: 'Wild' }
            ]
          }
        """)

        assert match(j.find("cat.kittens[*].id"), [ "#contains", 23 ])
        assert match(j.find("cat.kittens[*].id"), [ "#contains", 42 ])
        assert match(j.find("cat.kittens[*].id"), [ "#contains", 23,42 ])
        assert match(j.find("cat.kittens[*].id"), [ "#contains", 42,23 ])

        assert match(j.find("cat..name"), [ "Billie", "Bob", "Wild" ])

        assert match(j.find("cat.kittens"), [ "#contains", { "id": 42, "name": 'Wild' }, { "id": 23, "name": 'Bob' } ])

        assert match(j.find("cat.kittens"), [ "#contains", { "id": 42, "name": '#string' } ])

        # more asserts:
        assert match(j.find("cat..name"), [ "#contains", "Billie", "Bob", "Wild" ])

    def test_not_contains(self):
        # https://github.com/karatelabs/karate/tree/v1.5.1?tab=readme-ov-file#not-contains
        src = J.loads("{ bar: 1, baz: 'hello', ban: 'world' }")

        assert match(src, { None: "#!contains", "bar": 2 })
        assert match(src, { None: "#!contains", "huh": "#notnull" })

        src = J.loads("{ a: 1 }")
        assert match(src, dict(J.loads("{ a: '#number', b: '#notpresent' }")))
        assert match(src, dict(J.loads("{ a: '#number', b: '##null' }")))

        # more asserts:
        assert not match(src, { None: "#!contains", "a": 1 })
        assert match(src, { None: "#!contains", "a": "#string" })

        assert not match(src, { "a": "#object" })
        assert match(src, { None: "#!contains", "a": "#object" })

    def test_contains_only(self):
        # https://github.com/karatelabs/karate/tree/v1.5.1?tab=readme-ov-file#match-contains-only
        j = J.loads(data = "{ foo: [1, 2, 3] }")
        assert match(j.find("data.foo"), [ "#contains", 1 ])
        assert match(j.find("data.foo"), [ "#contains", 2 ])
        assert match(j.find("data.foo"), [ "#contains", 3, 2 ])

        assert match(j.find("data.foo"), [ "#contains only", 3, 2, 1])
        assert match(j.find("data.foo"), [ "#contains only", 2, 3, 1])
        assert not match(j.find("data.foo"), [ "#contains only", 2, 3])

    def test_contains_any(self):
        # https://github.com/karatelabs/karate/tree/v1.5.1?tab=readme-ov-file#match-contains-any
        j = J.loads(data = "{ foo: [1, 2, 3] }")
        assert match(j.find("data.foo"), [ "#contains any", 9, 2, 8 ])

        j = J.loads(data = "{ a: 1, b: 'x' }")
        assert match(j.data, { None: "#contains any", "b": 'x', "c": True })

        # more asserts:
        assert not match(j.data, { None: "#contains any", "b": '#ignore', "c": True })
        assert match(j.data, { None: "#contains any", "b": '#present', "c": True })
        assert not match(j.data, { None: "#contains any", "b": 'y', "c": True })
        assert not match(j.data, { None: "#contains any", "c": True })
        assert match(j.data, { None: "#contains any", "c": True , "d": "#notpresent"})
        assert not match(j.data, { None: "#contains any", "c": True , "d": "#ignore"}),  "TODO: '#contains any' and '#ignore'"

    def test_contains_deep(self):
        # https://github.com/karatelabs/karate/tree/v1.5.1?tab=readme-ov-file#match-contains-deep
        original = { "a": 1, "b": 2, "c": 3, "d": { "a": 1, "b": 2 } }
        expected = { "a": 1, "c": 3, "d": { "b": 2 } }
        assert match(original, { None: "#contains deep", **expected })
        assert not match(original, expected)

        original = { "a": 1, "arr": [ { "b": 2, "c": 3 }, { "b": 3, "c": 4 } ] }
        expected = { "a": 1, "arr": [ { "b": 2 }, { "c": 4 } ] }
        assert match(original, { None: "#contains deep", **expected })
        assert not match(original, expected)


    def test_contains_only_deep(self):
        # https://github.com/karatelabs/karate/tree/v1.5.1?tab=readme-ov-file#match-contains-only-deep
        original = { "foo": [ 'a', 'b' ] }
        expected =  { "foo": [ 'b', 'a' ] }
        assert match(original, { None: "#contains only deep", **expected })
        assert match(original, { None: "#contains deep", **expected })
        assert not match(original, { None: "#contains", **expected })
        assert not match(original, expected)

if __name__ == '__main__':
    unittest.main()
