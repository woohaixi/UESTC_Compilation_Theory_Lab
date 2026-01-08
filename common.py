from typing import List

# 种别码表
CODES = {
    'begin': 1, 'end': 2, 'integer': 3, 'if': 4, 'then': 5, 'else': 6,
    'function': 7, 'read': 8, 'write': 9, '标识符': 10, '常数': 11, '=': 12,
    '<>': 13, '<=': 14, '<': 15, '>=': 16, '>': 17, '-': 18, '*': 19,
    ':=': 20, '(': 21, ')': 22, ';': 23, 'EOLN': 24, 'EOF': 25
}

CODE_NAMES = {v: k for k, v in CODES.items()}


class Token:
    def __init__(self, lexeme: str, code: int, line: int = 0):
        self.lexeme = lexeme
        self.code = code
        self.line = line

    def __str__(self):
        name = CODE_NAMES.get(self.code, str(self.code))
        return f"{self.lexeme} {self.code}"


