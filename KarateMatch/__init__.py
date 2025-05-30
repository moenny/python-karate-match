from datetime import datetime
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

    def __init__(self):
        self.src = None
        self.level = 0
        self.indent_str = "  "
        self.path = []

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
        if comment != "":
            if fmt is None: self.fmt = self.comment
            if message != "": message = str(message) + " "
            message = message + (fmt % comment)

        if flag != " " and self.level > 0 and self.level <= len(self.path):
            message = self.path[self.level -1] + ": " + message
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

    def match(self, src, schema, **kwargs):
        # assert None is not None

        if not self.level: print()

        #self.print("=", "'%s' [%s] vs. '%s' [%s]" % (str(src), type(src).__name__, str(schema), type(schema).__name__))
        self.src = src
        
        if isinstance(schema, str) and schema[0] == "#":
            if schema == "#ignore":
                self.print_skip(src, "ignored")
                return True
            elif schema == "#notnull":
                return self.assert_ne(src, None, f"None")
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
                    schema = Eval(words[1], caller_f.f_globals, caller_f.f_locals).run
                elif words[0] == "#regex":
                    assert len(words) == 2, "oops, #regex expects 1 argument"
                    schema = re.compile(words[1])
                else:
                    r = Regex(words[0])
                    if r.match(r'^#\(([a-zA-Z0-9_]+)\)$'):
                        if r.group[1] in caller_f.f_locals:
                            return self.match(src, caller_f.f_locals[r.group[1]], **kwargs)
                        elif r.group[1] in caller_f.f_globals:
                            return self.match(src, caller_f.f_globals[r.group[1]], **kwargs)
                        else:
                            raise NameError(r.group[1])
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
                        raise NameError(words[0])

            """TODO:
                #? EXPR

              '3'  #? _ > 0
            ! '3'  #number? _ > 0

            { celsius: '#number', fahrenheit: '#? _ == $.celsius * 1.8 + 32' }
            """

            """
                #contains   some ...
                #containsany
                #containsonly
            """
#            print("'%s' [%s] vs. '%s' [%s]" % (str(src), type(src).__name__, str(schema), type(schema).__name__))
                
#        if type(schema) == type(None):
#            return self.assert_eq(type(src), schema, f"'{src}' is not null")

        if schema in [ bool, int, float, str ]:
            return self.assert_eq(type(src), schema, f"a {schema.__name__}")
        elif isinstance(src, dict):
            self.src = "{"
            rc = isinstance(schema, dict)
            if rc:
                self.assert_true(True, "a dict")
            else:
                self.assert_true(False, __class__.schema_info(schema))

            #self.print(" ", "{")
            self.level = self.level + 1
            self.path.append(None)

            if rc:
                for key in src.keys(): #, expect in iteritems(schema):
                    self.path[self.level -1] = key
                    if key not in schema or schema[key] == "#notpresent":
                        self.print_fail(src[key], "key exists UNEXPECTEDLY")
                        rc = False
                    elif schema[key] == "#present":
                        self.print_pass(src[key], "key exists")
                    elif not self.match(src[key], schema[key], **kwargs):
                        rc = False

                self.path.pop()

                for key in schema.keys() - src.keys(): 
                    self.print_fail("", f"missing key '{key}'")
                    rc = False

            else:
                for key in src.keys(): #, expect in iteritems(schema):
                    self.path[self.level -1] = key
                    self.print_fail(src[key], "key exists UNEXPECTEDLY")
                    rc = False
                self.path.pop()

            self.level = self.level - 1
            self.print(" ", "}")
            return rc
        elif isinstance(src, list):
            self.src = "["

            mode = "exact"
            if schema == list:
                schema = []
                mode = "none"

            rc = isinstance(schema, list)
            if rc:
                self.assert_true(True, "a list")
            else:
                self.assert_true(False, __class__.schema_info(schema))

            #self.print(" ", "[")
            self.level = self.level + 1
            self.path.append(None)

            if rc:
                for i in range(0, len(src)):
                    self.path[self.level -1] = str(i)
                    if i >= len(schema) or schema[i] == "#notpresent":
                        if mode == "none":
                            self.print_skip(src[i], "some element")
                        else:
                            self.print_fail(src[i], "element exists UNEXPECTEDLY")
                            rc = False
                    elif schema[i] == "#present":
                        self.print_pass(src[i], "element exists")
                    elif not self.match(src[i], schema[i], **kwargs):
                        rc = False
                    
                self.path.pop()

                for i in range(len(src),  len(schema)):
#                    self.path[self.level -1] = str(i)
                    self.print_fail("", f"missing key element {i}: {schema[i]}")
                    rc = False

            else:
                for i in range(0, len(src)):
                    self.path[self.level -1] = str(i)
                    self.print_fail(src[i], "element exists UNEXPECTEDLY")
                    rc = False
                
                self.path.pop()
                
            self.level = self.level - 1
            self.print(" ", "]")
            return rc
        else:
            return self._match(src, schema)

def match(src, schema = None, **kwargs):
    return KarateMatch().match(src, schema, **kwargs)

def match_json(src, schema = None, **kwargs):
    return KarateMatch().match(json5.loads(src), json5.loads(schema), **kwargs)
