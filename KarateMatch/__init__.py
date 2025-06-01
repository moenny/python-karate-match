from datetime import datetime
import copy
import inspect
import json5
import re


class Regex:

    def __init__(self, string:str):
        self.string = string

    def match(self, regex:str):
        r = re.match(regex, self.string)
        self.group = r
        return r

class Eval:

    def __init__(self, code, globals, locals):
        self.code = code
        self.globals = globals
        self.locals = locals

    def run(self, _):
        self.locals["_"] = _
        return eval(self.code, self.globals, self.locals)

class KarateMatch:

    """
    marker2type = \
        { "#null": None
        , "#array": list
        , "#object": dict
        }
    """

    def __init__(self, do_print = True):
        self.src = None
        self.level = 0
        self.indent_str = "  "
        self.path = []
        self.do_print = do_print

        self.comment = "# %s"
        self.comment_pass = self.comment
        self.comment_fail = self.comment
        self.comment_skip = self.comment
        self.color = True
        if self.color:
            self.comment_pass = "\033[32m" + self.comment + "\033[0m"
            self.comment_fail = "\033[31m" + self.comment + "\033[0m"
            self.comment_skip = "\033[33m" + self.comment + "\033[0m"

    def print(self, flag, message, comment="", fmt=None):
        if not self.do_print:
            return

        if comment != "":
            if fmt is None: self.fmt = self.comment
            if message != "": message = str(message) + " "
            message = message + (fmt % comment)

        if flag != " " and self.level > 0 and self.level <= len(self.path):
            message = str(self.path[self.level -1]) + ": " + message
        #print(self.indent_str * self.level + flag + " " + message)

        print(flag + " " + self.indent_str * self.level + message)

    def print_pass(self, message, comment):
        self.print("+", message, comment, self.comment_pass)
        return True

    def print_fail(self, message, comment):
        self.print("-", message, comment, self.comment_fail)
        return False

    def print_skip(self, message, comment):
        self.print("*", message, comment, self.comment_skip)
        return

    def assert_true(self, dst, is_message):
        if self.src is not None:
            pre = str(self.src)
        else:
            pre = "None"

        if dst:
            return self.print_pass(pre, "is " + is_message)
        else:
            return self.print_fail(pre, "is NOT " + is_message)

    def assert_false(self, dst, is_message):
        if self.src is not None:
            pre = str(self.src)
        else:
            pre = "None"

        if dst:
            return self.print_fail(pre, "is UNEXPECTEDLY " + is_message)
        else:
            return self.print_pass(pre, "is " + is_message)

    def assert_eq(self, src, dst, is_message):
        return self.assert_true(src == dst, is_message)

    def assert_ne(self, src, dst, is_message):
        return self.assert_false(src == dst, is_message)

    @staticmethod
    def schema2name(schema):
        if schema in [ bool, int, float, str ]:
            return "a " + schema.__name__
        elif isinstance(schema, dict):
            return "a dict"
        elif isinstance(schema, list):
            return "a list"
        elif hasattr(schema, 'match'):
            return "regex(" + schema.pattern + ")"
        elif hasattr(schema, '__self__') and isinstance(schema.__self__, Eval):
            return "eval(" + schema.__self__.code + ")"
        elif callable(schema):
            if schema.__name__[:3] == "is_":
                return schema.__name__[3:]
            else:
                return schema.__name__
        else:
            return None

    @staticmethod
    def schema_info(schema):
        name = __class__.schema2name(schema)
        if name is not None:
            return name
        else:
            return str(schema)

    @staticmethod
    def is_uuid(val):
        return re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$').match(val)

    @staticmethod
    def is_date(val):
        try:
            datetime.strptime(val, "%Y-%m-%d")
            return True
        except:
            return False


    def is_datetime(val):
        try:
            datetime.strptime(val, "%Y-%m-%dT%H:%M:%SZ")
            return True
        except:
            try:
                datetime.strptime(val, "%Y-%m-%dT%H:%M:%S%z")
                return True
            except:
                return False

    def _match(self, src, schema):
        if hasattr(schema, 'match'): # re.
            return self.assert_true(schema.match(src), __class__.schema_info(schema))
        elif callable(schema):
            return self.assert_true(schema.__call__(src), __class__.schema_info(schema))
        else:
            return self.assert_eq(src, schema, __class__.schema_info(schema))

    def match(self, src, schema, deep_mode = None, **kwargs):
        if not self.level and self.do_print: print()

        #self.print("=", "'%s' [%s] vs. '%s' [%s]" % (str(src), type(src).__name__, str(schema), type(schema).__name__))
        self.src = src

        if isinstance(schema, str) and schema[0] == "#":

            orig_schema = schema
            if schema[1] == "#":
                if src == None and schema not in [ "##null" ]:
                    self.print_skip(src, orig_schema)
                    return True
                else:
                    schema = schema[1:]

            if schema == "#ignore":
                self.print_skip(src, orig_schema)
                return True
            elif schema == "#notnull":
                return self.assert_ne(src, None, orig_schema)
            elif schema == "#null":
                schema = None
            elif schema == "#object":
                schema = dict
            elif schema == "#boolean":
                schema = bool
            elif schema == "#number":
                schema = float
            elif schema == "#string":
                schema = str
            elif schema == "#uuid":
                #schema = re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
                schema = __class__.is_uuid #re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
            #
            elif schema == "#date":
                schema = __class__.is_date
            elif schema == "#datetime":
                schema = __class__.is_datetime

            #
            elif schema == "#integer":
                schema = int
            #
            else:
                # get caller frame
                caller_f = inspect.currentframe().f_back
                while caller_f.f_code.co_filename == __file__: caller_f = caller_f.f_back

                words = schema.split(' ', 1)
                if words[0] == "#array" or words[0] == "#[]":
                    if len(words) == 2 and isinstance(src, list):
                        schema = []
                        for i in range(len(src)): 
                            if words[1][0] == "#":
                                schema.append(words[1])
                            # TODO: expr
                            else:
                                schema.append("#(" + words[1] + ")")
                    else:
                        schema = list
                elif words[0] == "#?":
                    assert len(words) == 2, "oops, #? expects 1 argument"
                    schema = Eval(words[1], caller_f.f_globals, caller_f.f_locals).run #(src)
                elif words[0] == "#regex":
                    assert len(words) == 2, "oops, #regex expects 1 argument"
                    schema = re.compile(words[1])
                else:
                    r = Regex(words[0])
                    if r.match(r'^#\((([a-zA-Z0-9_]+)(:?\..*)?)\)$'):
                        if r.group[2] in caller_f.f_locals or r.group[2] in caller_f.f_globals:
                            schema = Eval(r.group[1], caller_f.f_globals, caller_f.f_locals).run(src)
                            return self.match(src, schema, **kwargs)
                        else:
                            raise NameError(r.group[2] + " in " + schema)
                    elif r.match(r'^#\[([0-9]+)\]$'):
                        schema = []
                        if len(words) == 1:
                            s = "#present"
                        elif len(words) == 2:
                            s = words[1]
                        else:
                            raise ValueError(schema)

                        for i in range(int(r.group[1])): schema.append(s)
                    else:
                        raise NameError(schema)

            """TODO:
                #? EXPR

              '3'  #? _ > 0
            ! '3'  #number? _ > 0

            { celsius: '#number', fahrenheit: '#? _ == $.celsius * 1.8 + 32' }
            """

            """
                #contains      ALL array elements are present but in ANY ORDER - with extra elements
                #containsonly  ALL array elements are present but in ANY ORDER - without extra elements
                #containsany   ANY of the given array elements are present.
            """
#            print("'%s' [%s] vs. '%s' [%s]" % (str(src), type(src).__name__, str(schema), type(schema).__name__))
                
#        if type(schema) == type(None):
#            return self.assert_eq(type(src), schema, f"'{src}' is not null")

        def check_struct(src, schema, rc, mode, src_keys, schema_keys, deep_mode):
            schema_extra_value_schema = \
                { "#contains":      "#ignore"
                , "#contains only": "#notpresent"
                , "#contains any":  "#ignore"
                }

            deep_modes = \
                { "#contains deep": "#contains"
                , "#contains only deep": "#contains only"
                }

            schema = copy.deepcopy(schema)

            if rc:
                first = 0 if isinstance(schema, list) else None
                if first in schema_keys and isinstance(schema[first], str):
                    if schema[first] in deep_modes or schema[first] in schema_extra_value_schema:
                        mode = schema[first]
                        del schema[first]
                        schema_keys = list(schema_keys)
                        schema_keys.remove(first)

                self.assert_true(True, __class__.schema2name(schema) + f" ({mode})")
                if mode in deep_modes:
                    deep_mode = mode
                    mode = deep_modes[deep_mode]
            else:
                self.assert_true(False, __class__.schema_info(schema))

            self.level = self.level + 1
            self.path.append(None)

            if rc:
                if isinstance(src, list) and mode in schema_extra_value_schema:
                    for i in src_keys:
                        x = i
                        while x < len(schema) and not KarateMatch(do_print=False).match(src[i], schema[x], deep_mode=deep_mode, **kwargs):
                            x = x + 1;

                        if x >= len(schema):
                            if i < len(schema):
                                schema.append(schema[i])
                                schema[i] = schema_extra_value_schema[mode]
                            else:
                                schema.append(schema_extra_value_schema[mode])
                        elif x != i:
                            tmp = schema[i]
                            schema[i] = schema[x]
                            schema[x] = tmp

                    schema_keys = range(0, len(schema))

                any = False
                for key in src_keys:
                    self.path[self.level -1] = key
                    if key not in schema_keys or schema[key] == "#notpresent":
                        if mode in [ "#contains" , "#contains any" ]:
                            self.print_skip(src[key], "some extra key")
                        else:
                            self.print_fail(src[key], "key exists UNEXPECTEDLY")
                            rc = False
                    elif schema[key] == "#present":
                        self.print_pass(src[key], schema[key])
                        any = True
                    elif self.match(src[key], schema[key], deep_mode=deep_mode, **kwargs):
                        any = True
                    else:
                        rc = False

                self.path.pop()

                for key in list(set(schema_keys)-set(src_keys)):
                    if isinstance(schema[key], str) and schema[key][0:2] == "##":
                        self.print_skip("", f"{key}: {schema[key]} (not exists)")
                    elif schema[key] == "#notpresent":
                        self.print_pass("", f"{key}: {schema[key]}")
                        any = True
                    elif schema[key] == "#ignore":
                        self.print_skip("", f"{key}: {schema[key]}")
                    elif mode == "#contains any":
                        self.print_skip("", f"{key}: {schema[key]}")
                    else:
                        self.print_fail("", f"{key}: {schema[key]} (missing)")
                        rc = False

                if rc and mode == "#contains any" and not any:
                    rc = False
            else:
                for key in src_keys:
                    self.path[self.level -1] = key
                    self.print_fail(src[key], "key exists UNEXPECTEDLY")
                    rc = False
                self.path.pop()

            self.level = self.level - 1
            return rc

        mode = deep_mode or "#equals"
        if schema in [ bool, int, float, str ]:
            return self.assert_eq(type(src), schema, f"a {schema.__name__}")
        elif isinstance(src, dict):
            self.src = "{"
            if schema == dict:
                schema = {}
                mode = "#contains"

            rc = isinstance(schema, dict)
            rc = check_struct(src, schema, rc, mode, src.keys(), schema.keys() if rc else None, deep_mode)

            self.print(" ", "}")
            return rc
        elif isinstance(src, list):
            self.src = "["
            if schema == list:
                schema = []
                mode = "#contains"

            rc = isinstance(schema, list)
            rc = check_struct(src, schema, rc, mode, range(0, len(src)), range(0, len(schema)) if rc else None, deep_mode)

            self.print(" ", "]")
            return rc
        else:
            return self._match(src, schema)

def match(src, schema = None, **kwargs):
    return KarateMatch().match(src, schema, **kwargs)

def match_json(src, schema = None, **kwargs):
    return KarateMatch().match(json5.loads(src), json5.loads(schema), **kwargs)
