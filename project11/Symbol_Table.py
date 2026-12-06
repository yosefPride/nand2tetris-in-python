class SymbolTable:
    # TODO: check for variables in the class scope if they aren't found in the subroutine scope.
    # TODO: create a class scope table and a subroutine scope table (instead of the current 4)

    def __init__(self):
        self.fields = {}
        self.statics = {}
        self.args = {}
        self.vars = {}
        # self.class_scope = {}
        # self.subroutine_scope = {}

    def start_subroutine(self) -> None:
        self.vars.clear()
        self.args.clear()
        # self.subroutine_scope.clear()

    def define(
        self, identifier_name: str, identifier_type: str, identifier_kind: str
    ) -> None:
        if identifier_kind == "field":
            self.fields[identifier_name] = (identifier_type, "this")
        elif identifier_kind == "static":
            self.statics[identifier_name] = (identifier_type, "static")
        elif identifier_kind == "var":
            self.vars[identifier_name] = (identifier_type, "local")
        elif identifier_kind == "arg":
            self.args[identifier_name] = (identifier_type, "argument")

    def var_count(self, identifier_kind: str) -> int:
        counts = {
            "var": self.vars,
            "arg": self.args,
            "field": self.fields,
            "static": self.statics,
        }
        try:
            return len(counts[identifier_kind])
        except KeyError:
            raise ValueError("Invalid identifier kind") from None

    def kind_of(self, identifier_name: str) -> str:
        for table in (self.vars, self.args, self.fields, self.statics):
            if identifier_name in table:
                return table[identifier_name][1]

        raise ValueError("Invalid identifier")

    def type_of(self, identifier_name: str) -> str:
        for table in (self.vars, self.args, self.fields, self.statics):
            if identifier_name in table:
                return table[identifier_name][0]

        raise ValueError("Invalid identifier")

    def index_of(self, identifier_name: str) -> int:
        for table in (self.vars, self.args, self.fields, self.statics):
            if identifier_name in table:
                key_list = list(table.keys())
                return key_list.index(identifier_name)

        raise ValueError("must be an identifier type.")
