from datetime import datetime
import json5
import re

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
            return schema.__name__
        elif isinstance(schema, dict):
            return "dict"
        elif isinstance(schema, list):
            return "list"
        elif hasattr(schema, 'match'):
            return "regex(" + schema.pattern + ")"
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
            return "a " + name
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



    def match(self, src, schema):
        # assert None is not None

        if not self.level: print()

        #self.print("=", "'%s' [%s] vs. '%s' [%s]" % (str(src), type(src).__name__, str(schema), type(schema).__name__))
        self.src = src
        
        if isinstance(schema, str) and schema[0] == "#":
            words = schema.split(' ')
            if schema == "#ignore":
                self.print_skip(src, "ignored")
                return True
            elif schema == "#notnull":
                return self.assert_ne(src, None, f"None")
            elif schema == "#null":
                schema = None
            elif schema == "#array" or schema == "#[]":
                schema = list
            elif schema == "#object":
                schema = dict
            elif schema == "#boolean":
                schema = bool
            elif schema == "#number":
                schema = float # FIXME?
            elif schema == "#string":
                schema = str
            elif schema == "#uuid":
                #schema = re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
                schema = __class__.is_uuid #re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
            elif words[0] == "#regex":
                assert len(words) == 2, "oops, to many argument for #regex"
                schema = re.compile(words[1])
            #
            elif schema == "#date":
                schema = __class__.is_date
            elif schema == "#datetime":
                schema = __class__.is_datetime


            """TODO:
                #? EXPR
                #[NUM] EXPR
                #(EXPR)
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
                    elif not self.match(src[key], schema[key]):
                        rc = False

                self.path.pop()

                for key in schema.keys() - src.keys(): 
                    self.print_fail("", f"missing key '{key}'")

            else:
                for key in src.keys(): #, expect in iteritems(schema):
                    self.path[self.level -1] = key
                    self.print_fail(src[key], "key exists UNEXPECTEDLY")
                self.path.pop()

            self.level = self.level - 1
            self.print(" ", "}")
            return rc
        elif isinstance(src, list):
            self.src = "["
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
                        self.print_fail(src[i], "element exists UNEXPECTEDLY")
                        rc = False
                    elif schema[i] == "#present":
                        self.print_pass(src[i], "element exists")
                    elif not self.match(src[i], schema[i]):
                        rc = False
                    
                self.path.pop()

                for i in range(len(src),  len(schema)): 
#                    self.path[self.level -1] = str(i)
                    self.print_fail("", f"missing key element {i}: {schema[i]}")

            else:
                for i in range(0, len(src)):
                    self.path[self.level -1] = str(i)
                    self.print_fail(src[i], "element exists UNEXPECTEDLY")
                
                self.path.pop()
                
            self.level = self.level - 1
            self.print(" ", "]")
            return rc
        elif hasattr(schema, 'match'):
            return self.assert_true(schema.match(src), __class__.schema_info(schema))
        elif callable(schema):
            return self.assert_true(schema.__call__(src), __class__.schema_info(schema))
        else:
            return self.assert_eq(src, schema, __class__.schema_info(schema))

def match(src, schema = None):
    return KarateMatch().match(src, schema)

def match_json(src, schema = None):
    return KarateMatch().match(json5.loads(src), json5.loads(schema))
