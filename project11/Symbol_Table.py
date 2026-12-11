#!/bin/python3

class SymbolTable:
    # TODO: check for variables in the class scope if they aren't found in the subroutine scope.
    # TODO: create a class scope table and a subroutine scope table (instead of the current 4)

    def __init__(self):
        self.fields = {}
        self.statics = {}
        self.args = {}
        self.vars = {}

    def start_subroutine(self) -> None:
        self.vars.clear()
        self.args.clear()

    def define(
        self, identifier_name: str, identifier_type: str, identifier_kind: str
    ) -> None:
        if identifier_kind == "field":
            self.fields[identifier_name] = (identifier_type, "this", len(self.fields))
        elif identifier_kind == "static":
            self.statics[identifier_name] = (identifier_type, "static", len(self.statics))
        elif identifier_kind == "var":
            self.vars[identifier_name] = (identifier_type, "local", len(self.vars))
        elif identifier_kind == "arg":
            self.args[identifier_name] = (identifier_type, "argument", len(self.args))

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

    def _find_identifier(self, identifier_name: str) -> str:
        for table in (self.vars, self.args, self.fields, self.statics):
            if identifier_name in table:
                return table[identifier_name]
            
        raise ValueError("Invalid identifier") 

    def kind_of(self, identifier_name: str) -> str:
        return self._find_identifier(identifier_name)[1]

    def type_of(self, identifier_name: str) -> str:
        return self._find_identifier(identifier_name)[0]

    def index_of(self, identifier_name: str) -> int:
        return self._find_identifier(identifier_name)[2]
