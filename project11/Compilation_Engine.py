#!/bin/python3

from Jack_Tokenizer import JackTokenizer
from Symbol_Table import SymbolTable
from VM_Writer import VMWriter


class CompilationEngine:
    def __init__(self, input_file_path, output_file):
        self.input_file = open(input_file_path, "r")

        self.tokenizer = JackTokenizer(input_file_path)
        self.vm_writer = VMWriter(output_file)
        self.symbol_table = SymbolTable()

        self.class_name = ""
        self.label_counter = 0
        self.objects = {}  # TODO: Must be a better way to do this.

    def _get_unique_label(self, base_name):
        label = f"{base_name}_{self.label_counter}"
        self.label_counter += 1
        return label

    def _advance(self):
        self.tokenizer.advance()

    def _current_token(self) -> str:
        return self.tokenizer.get_current_token()

    def _define_variables(self, iden_kind: str) -> int:
        self._advance()
        iden_type = self._current_token()
        num_locals = 0
        while self._current_token() != ";":
            self._advance()
            self.symbol_table.define(self._current_token(), iden_type, iden_kind)
            if iden_type not in self.tokenizer.keywords:
                self.objects[str(self._current_token())] = str(iden_type)
            self._advance()
            if iden_kind == "var":
                num_locals += 1
        return num_locals

    def compile_class(self):
        """
        Class syntax:
            'class' className '{' classVarDec* subroutineDec* '}'
        """
        self._advance()
        self._advance()
        self.class_name = self._current_token()
        self._advance()
        while self.tokenizer.has_more_tokens() and self._current_token() != "}":
            if self._current_token() in {"field", "static"}:
                self.compile_class_var_dec()
            elif self._current_token() in {
                "constructor",
                "function",
                "method",
            }:
                self.compile_subroutine()
            self._advance()

        self.close()

    def compile_class_var_dec(self):
        """
        Class variable declaration syntax:
            ('static' | 'field') type varName (',' varName)* ';'
        """
        self._define_variables(iden_kind=self._current_token())

    def compile_subroutine(self):
        """
        Subroutine syntax:
            subroutineKind type subroutineName '(' parameterList ')' subroutineBody
        """
        subroutine_kind = self._current_token()
        if (
            subroutine_kind == "method"
        ):  # every method must have "this" as its first argument.
            self.symbol_table.define("this", self.class_name, "arg")
        self.symbol_table.start_subroutine()  # creates new subroutine symbol table.
        self._advance()
        self._advance()
        subroutine_name = self._current_token()
        self._advance()  # '('
        self.compile_parameter_list()
        self._advance()  # ')'

        self.compile_subroutine_body(subroutine_kind, subroutine_name)

    def compile_subroutine_body(self, subroutine_kind: str, subroutine_name: str):
        self._advance()  # '{'
        num_locals = 0

        while self._current_token() == "var":
            num_locals += self.compile_var_dec()
            self._advance()
        self.vm_writer.write_function(
            self.class_name + "." + subroutine_name, num_locals
        )
        if subroutine_kind == "constructor":
            # setting the amount of space to allocate according to how many field variables there are.
            self.vm_writer.write_push("constant", self.symbol_table.var_count("field"))
            self.vm_writer.write_call("Memory.alloc", 1)
            # anchors 'this' at the base address. so that when the constructor gets called, the caller can then use the base address of the object
            self.vm_writer.write_pop("pointer", 0)
        elif subroutine_kind == "method":
            self.vm_writer.write_push("argument", 0)
            self.vm_writer.write_pop("pointer", 0)

        self.compile_statements()

    def compile_parameter_list(self):
        """
        Adds all parameters to the argument symbol table.

        PARAMETER LIST SYNTAX:
            type varName (',' type varName)*
        """
        # (int ax, int ay, int asize)
        while self._current_token() != ")":
            self._advance()
            if self._current_token() != ")":
                iden_type = self._current_token()  # type. and I should think about the possibility of it being an 'identifier'
                # print("\niden type: ", self._current_token())
                self._advance()
                # print("iden name: ", self._current_token())
                self.symbol_table.define(
                    self._current_token(), iden_type, "arg"
                )  # varName
                self._advance()
                # print("comma or ')':", self._current_token(), '\n')

    def compile_var_dec(self):
        """
        Var dec syntax:
            'var' type varName (',' varName)* ';'

        Declares one or more variables of the specified type.
        """
        return self._define_variables("var")

    def compile_statements(self):
        while (token := self._current_token()) in {
            "if",
            "while",
            "let",
            "do",
            "return",
        }:
            if token == "if":
                self.compile_if_statement()
            elif token == "while":
                self.compile_while_statement()
            elif token == "let":
                self.compile_let_statement()
            elif token == "do":
                self.compile_do_statement()
            elif token == "return":
                self.compile_return_statement()
            else:
                raise ValueError("Invalid statement keyword")

    def compile_if_statement(self):
        """
        if-else syntax:
            'if' '(' expression ')' '{' statements '}' ('else' '{' statements '}')? zero or one.

        VM TRANSLATION:
            expression
            'not'
            if-goto else_label
            statements
            goto after_else
            else_label
            statements
            after_else
        """
        self._advance()  # '('
        self._advance()  # expression
        self.compile_expression()
        self.vm_writer.write_arithmetic("~")  # not
        else_label = self._get_unique_label("L")
        self.vm_writer.write_if(else_label)
        self._advance()  # ')'
        self._advance()  # '{'
        after_else = self._get_unique_label("L")
        self.compile_statements()
        self._advance()

        if self._current_token() == "else":
            self.vm_writer.write_goto(after_else)
        self.vm_writer.write_label(else_label)

        if self._current_token() == "else":
            self._advance()  # '{'
            self._advance()
            self.compile_statements()
            self.vm_writer.write_label(after_else)
            self._advance()

    def compile_while_statement(self):
        """
        while statement syntax:
            'while' '(' expression ')' '{' statements '}'
        """
        self._advance()
        self._advance()  # '('
        expression_false = self._get_unique_label("L")
        self.vm_writer.write_label(expression_false)
        self.compile_expression()
        self.vm_writer.write_arithmetic("~")
        expression_true = self._get_unique_label("L")
        self.vm_writer.write_if(expression_true)
        self._advance()  #')'
        self._advance()  #'{'
        self.compile_statements()
        self.vm_writer.write_goto(expression_false)
        self.vm_writer.write_label(expression_true)
        self._advance()

    def compile_let_statement(self):
        """
        let syntax:
            'let' varName ('[' expression ']')? '=' expression ';'

        Example:
            let y = y + dy;

        VM translation:
            push this 1
            push local 1
            add
            pop this 1
        """
        # when I encounter a variable, I look it up in the subroutine level symbol table, if it isn't there, I look it up in the class level symbol table,
        # and if I can't find it there either, then it must be undefined.
        self._advance()
        pop_to = self._current_token()
        self._advance()  # '[' or '='
        if self._current_token() == "[":
            # let arr[i] = x == push arr, compileExpression, add, compileExpression, pop temp 0 ,pop pointer 1, push temp 0, pop that 0
            self.vm_writer.write_push(
                self.symbol_table.kind_of(pop_to), self.symbol_table.index_of(pop_to)
            )
            self._advance()
            self.compile_expression()
            self.vm_writer.write_arithmetic("+")
            self._advance()
            self._advance()
            self.compile_expression()
            self.vm_writer.write_pop("temp", 0)
            self.vm_writer.write_pop("pointer", 1)
            self.vm_writer.write_push("temp", 0)
            self.vm_writer.write_pop("that", 0)
            self._advance()
        else:
            self._advance()
            self.compile_expression()
            self._advance()
            if self._current_token() == "=":
                self._advance()
                self.compile_expression()
                self._advance()
            self.vm_writer.write_pop(
                self.symbol_table.kind_of(pop_to), self.symbol_table.index_of(pop_to)
            )

    def compile_do_statement(self):
        """
        Do statement syntax:
            'do' subroutineCall ';'

        Subroutine call syntaxs:
            1. subroutineName '(' expressionList ')'
            2. (className | varName) '.' subroutineName '(' expressionList ')'
        """
        self._advance()
        self.compile_expression()
        self._advance()
        self.vm_writer.write_pop("temp", 0)  # gets rid of the return value.

    def compile_return_statement(self):
        """Return statement syntax: 'return', optionally followed by an expression, and terminated by a semicolon (`;`)."""
        self._advance()
        if self._current_token() == ";":
            self.vm_writer.write_push("constant", 0)
        else:
            self.compile_expression()
        self.vm_writer.write_return()
        self._advance()

    def compile_expression(self):
        """An expression consists of a term, optionally followed by one or more operator-term pairs."""
        special_ops: dict = {"*": "Math.multiply", "/": "Math.divide"}

        self.compile_term()
        if self._current_token() in self.vm_writer.arithmetic_commands:
            op = self._current_token()
            self._advance()
            self.compile_term()
            self.vm_writer.write_arithmetic(op)
        elif self._current_token() in {"*", "/"}:
            op = self._current_token()
            self._advance()
            self.compile_term()
            self.vm_writer.write_call(special_ops[op], 2)

    def compile_expression_list(self):
        """A list of zero or more expressions."""
        self._advance()
        num_args = 0
        while self._current_token() != ")":
            self.compile_expression()
            if self._current_token() != ")":
                self._advance()  # this is to _advance past the commas ','.
            num_args += 1
        return num_args

    def _compile_term_int(self):
        self.vm_writer.write_push("constant", self._current_token())
        self._advance()

    def _compile_term_string(self):
        string = self._current_token()
        self.vm_writer.write_push("constant", len(string))
        self.vm_writer.write_call("String.new", 1)
        for i in range(len(string)):
            self.vm_writer.write_push("constant", ord(string[i]))
            self.vm_writer.write_call(
                "String.appendChar", 2
            )  # two, because I need to keep "this 0" in mind.

    def _compile_term_keyword(self):
        if self._current_token() in ("false", "null"):
            self.vm_writer.write_push("constant", 0)
        elif self._current_token() == "true":
            self.vm_writer.write_push("constant", 1)
            self.vm_writer.write_arithmetic("neg")
        else:
            self.vm_writer.write_push("pointer", 0)
        self._advance()

    def _compile_term_identifier(self):
        iden_name = self._current_token()
        self._advance()
        if self._current_token() == ".":
            self._advance()  # subroutine name
            subroutine_name = self._current_token()
            self._advance()  # '('
            num_args = self.compile_expression_list()
            if iden_name in self.objects:
                self.vm_writer.write_push(
                    self.symbol_table.kind_of(iden_name),
                    self.symbol_table.index_of(iden_name),
                )
                self.vm_writer.write_call(
                    self.objects[iden_name] + "." + subroutine_name,
                    num_args + 1,
                )  # +1 to include 'this'
            else:
                self.vm_writer.write_call(iden_name + "." + subroutine_name, num_args)
            self._advance()

        elif self._current_token() == "[":
            # let x = arr[i] == push arr, push index, add, pop pointer 1, push that 0, pop x
            self.vm_writer.write_push(
                self.symbol_table.kind_of(iden_name),
                self.symbol_table.index_of(iden_name),
            )
            self._advance()
            self.compile_expression()
            self._advance()  # ']'
            self.vm_writer.write_arithmetic(
                "+"
            )  # add the index to the base address of the array.
            self.vm_writer.write_pop("pointer", 1)  # I pop the index into "that 0".
            self.vm_writer.write_push("that", 0)

        elif self._current_token() == "(":
            self.vm_writer.write_push("pointer", 0)
            num_args = self.compile_expression_list()
            self.vm_writer.write_call(
                self.class_name + "." + iden_name, num_args + 1
            )  # + 1 because of "this"
            self._advance()

        else:
            self.vm_writer.write_push(
                self.symbol_table.kind_of(iden_name),
                self.symbol_table.index_of(iden_name),
            )

    def _compile_term_symbol(self):
        if self._current_token() == "(":
            self._advance()
            self.compile_expression()
            self._advance()
        elif self._current_token() in {"-", "~"}:
            op = "neg" if self._current_token() == "-" else self._current_token()
            self._advance()
            self.compile_expression()
            self.vm_writer.write_arithmetic(op)

    def compile_term(self):
        """Term syntax:
        `intConst`
        | `strConst`
        | `keywordConst`
        | `varName`
        | `varName [ expression ]`
        | `subroutineCall`
        | `( expression )`
        | `unaryOp term`.
        """
        match self.tokenizer.token_type():
            case "int_const":
                self._compile_term_int()
            case "string_const":
                self._compile_term_string()
            case "keyword":
                self._compile_term_keyword()
            case "identifier":
                self._compile_term_identifier()
            case "symbol":
                self._compile_term_symbol()
            case _:
                raise ValueError(
                    f"Unexpected token type: {self.tokenizer.token_type()}"
                )

    def close(self):
        self.tokenizer.close()
        self.input_file.close()
        self.vm_writer.close()


if __name__ == "__main__":
    code_generator = CompilationEngine("./Pong/PongGame.jack", "./Pong/PongGame.vm")
    code_generator.compile_class()
