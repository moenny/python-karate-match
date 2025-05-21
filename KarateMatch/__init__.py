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

    def print(self, flag, message):
        if flag != " " and self.level > 0 and self.level <= len(self.path):
            message = self.path[self.level -1] + ": " + message
        #print(self.indent_str * self.level + flag + " " + message)
        print(flag + " " + self.indent_str * self.level + message)

    def print_pass(self, message):
        self.print("+", message)
        return True

    def print_fail(self, message):
        self.print("-", message)
        return False

    def print_skip(self, message):
        self.print("*", message)
        return

    def assert_true(self, dst, is_message):
        if self.src is not None:
            pre = str(self.src)
        else:
            pre = "None"

        if pre != "": pre = pre + " "

        if dst:
            return self.print_pass(pre + "-- is " + is_message)
        else:
            return self.print_fail(pre + "-- is NOT " + is_message)

    def assert_false(self, dst, is_message):
        if self.src is not None:
            pre = str(self.src)
        else:
            pre = "None"

        if pre != "": pre = pre + " "

        if dst:
            return self.print_fail(pre + "-- is  UNEXPECTEDLY " + is_message)
        else:
            return self.print_pass(pre + "-- is " + is_message)

    def assert_eq(self, src, dst, is_message):
        return self.assert_true(src == dst, is_message)

    def assert_ne(self, src, dst, is_message):
        return self.assert_false(src == dst, is_message)

    def match(self, src, schema):
        # assert None is not None

        if not self.level: print()

        #self.print("=", "'%s' [%s] vs. '%s' [%s]" % (str(src), type(src).__name__, str(schema), type(schema).__name__))
        self.src = src
        
        if isinstance(schema, str) and schema[0] == "#":
            if schema == "#ignore":
                self.print_skip(f"{src} -- ignored")
                return True
            elif schema == "#notnull":
                return self.assert_ne(src, None, f"None")
            elif schema == "#null":
                schema = None
            elif schema == "#array":
                schema = list
            elif schema == "#object":
                schema = dict

#            print("'%s' [%s] vs. '%s' [%s]" % (str(src), type(src).__name__, str(schema), type(schema).__name__))
                
#        if type(schema) == type(None):
#            return self.assert_eq(type(src), schema, f"'{src}' is not null")

        if schema in [ bool, int, float, str ]:
            return self.assert_eq(type(src), schema, f"a {schema.__name__}")
        elif isinstance(src, dict):
            self.src = ""
            rc = isinstance(schema, dict)
            if rc:
                self.assert_true(True, "a dict")
            else:
                self.assert_true(False, f"{schema}")

            #self.print(" ", "{")
            self.level = self.level + 1
            self.path.append(None)

            if rc:
                for key in src.keys(): #, expect in iteritems(schema):
                    self.path[self.level -1] = key
                    if key not in schema or schema[key] == "#notpresent":
                        self.print_fail(f"{src[key]} -- key exists UNEXPECTEDLY")
                        rc = False
                    elif schema[key] == "#present":
                        self.print_pass(f"{src[key]} -- key exists")
                    elif not self.match(src[key], schema[key]):
                        rc = False

                self.path.pop()

                for key in schema.keys() - src.keys(): 
                    self.print_fail(f"-- missing key '{key}'")

            else:
                for key in src.keys(): #, expect in iteritems(schema):
                    self.path[self.level -1] = key
                    self.print_fail(f"{src[key]} -- key exists UNEXPECTEDLY")
                self.path.pop()

            self.level = self.level - 1
            #self.print(" ", "}")
            return rc
        elif isinstance(src, list):
            self.src = ""
            rc = isinstance(schema, list)
            if rc:
                self.assert_true(True, "a list")
            else:
                self.assert_true(False, f"{schema}")

            #self.print(" ", "[")
            self.level = self.level + 1
            self.path.append(None)

            if rc:
                for i in range(0, len(src)):
                    self.path[self.level -1] = str(i)
                    if i >= len(schema) or schema[i] == "#notpresent":
                        self.print_fail(f"{src[i]} -- element exists UNEXPECTEDLY")
                        rc = False
                    elif schema[i] == "#present":
                        self.print_pass(f"{src[i]} -- element exists")
                    elif not self.match(src[i], schema[i]):
                        rc = False
                    
                self.path.pop()

                for i in range(len(src),  len(schema)): 
#                    self.path[self.level -1] = str(i)
                    self.print_fail(f"-- missing key element {i}: {schema[i]}")

            else:
                for i in range(0, len(src)):
                    self.path[self.level -1] = str(i)
                    self.print_fail(f"{src[i]} -- element exists UNEXPECTEDLY")
                
                self.path.pop()
                
            self.level = self.level - 1
            #self.print(" ", "]")
            return rc
        else:
            return self.assert_eq(src, schema, f"{schema}")

def match(src, schema = None):
    return KarateMatch().match(src, schema)
