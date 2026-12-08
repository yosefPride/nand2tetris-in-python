#!/usr/bin/python3

import re
from typing import TextIO


class JackTokenizer:
    def __init__(self, file_path):
        try:
            self.file: TextIO = open(file_path, "r")
        except FileNotFoundError as e:
            raise FileNotFoundError(f"Error: {file_path} not found.") from e
        self._current_token = ""
        self.tokens = []
        self.keywords = ['class', 'method', 'function','constructor', 'int', 'boolean', 'char', 'void', 'var', 'static',
                         'field', 'let', 'do', 'if', 'else', 'while', 'return', 'true', 'false', 'null', 'this']
        self.symbols = ['[', ']', '{', '}', '(', ')', '=', '.', ',', '/', '+', '-', '*', '>', '<', ';', '&', '~', '|']

    def has_more_tokens(self):
        current_line = self.file.tell()
        line = self.file.readline()
        if line:  # check whole line so that it won't stop at an '\n' character
            self.file.seek(current_line)
            return True
        return False

    def advance(self):
        if not self.has_more_tokens():
            raise ValueError("No more tokens!")
        if not self.tokens:
            line = self.file.readline().split("//")[0].strip()
            line = line.split("/**")[0].strip()  # get rid of comments and whitespace
            if line.startswith("*"):
                line = line.split("*")[0].strip()
            regex = r'"[^"]*"|[{}()[\].,;+\-*/&|<>=~]|\w+'  # keeps a string in its original form so that I can check
            # for strings in "token_type()". allows the set of characters and alphanumeric values (including '_').
            self.tokens = re.findall(
                regex, line
            )  # separates the line into individual tokens
        if self.tokens:
            self._current_token = self.tokens.pop(0)
        else:
            self.advance()

    def token_type(self):
        if self._current_token in self.keywords:
            return "keyword"
        if self._current_token in self.symbols:
            return "symbol"
        if (
            re.match(r"^[A-Za-z_]\w*$", self._current_token)
            and self._current_token not in self.keywords
        ):
            return "identifier"
        if self._current_token.isdigit():
            return "int_const"
        if self._current_token.startswith('"') and self._current_token.endswith('"'):
            return "string_const"
        raise ValueError("Invalid token type") 

    def get_current_token(self) -> str:
        if self.token_type() == "string_const":
            token: str = self._current_token.split('"')[1]
            return token
        return self._current_token

    def close(self):
        self.file.close()
