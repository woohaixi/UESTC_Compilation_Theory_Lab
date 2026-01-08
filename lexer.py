import re
from typing import List, Tuple
from common import CODES, Token

class Lexer:
    def __init__(self, filename: str):
        self.filename = filename
        self.tokens: List[Token] = []
        self.errors: List[str] = []
        self.current_line = 1
        self.content = self.read_file()

    def read_file(self) -> str:
        try:
            with open(self.filename, 'r', encoding='utf-8') as f:
                return f.read() + '\n'
        except FileNotFoundError:
            print(f"Error: File {self.filename} not found")
            return ""

    def run(self) -> Tuple[List[Token], List[str]]:
        if not self.content:
            return [], ["File not found"]

        pos = 0
        n = len(self.content)

        while pos < n:
            char = self.content[pos]

            # 处理空白字符
            if char.isspace():
                if char == '\n':
                    self.tokens.append(Token('EOLN', 24, self.current_line))
                    self.current_line += 1
                pos += 1
                continue

            # 处理标识符和关键字
            if char.isalpha():
                match = re.match(r'[a-zA-Z][a-zA-Z0-9]*', self.content[pos:])
                if match:
                    lexeme = match.group(0).lower()
                    code = CODES.get(lexeme, 10)  # 10 for 标识符
                    self.tokens.append(Token(lexeme, code, self.current_line))
                    pos += len(lexeme)
                    continue

            # 处理数字
            if char.isdigit():
                match = re.match(r'\d+', self.content[pos:])
                if match:
                    lexeme = match.group(0)
                    self.tokens.append(Token(lexeme, 11, self.current_line))  # 11 for 常数
                    pos += len(lexeme)
                    continue

            # 处理运算符和分隔符
            # 先检查多字符运算符
            found = False
            for op, code in [(':=', 20), ('<>', 13), ('<=', 14), ('>=', 16)]:
                if pos + len(op) <= n and self.content[pos:pos + len(op)] == op:
                    self.tokens.append(Token(op, code, self.current_line))
                    pos += len(op)
                    found = True
                    break

            if found:
                continue

            # 处理单字符运算符
            if char in CODES:
                self.tokens.append(Token(char, CODES[char], self.current_line))
                pos += 1
                continue

            # 非法字符
            self.errors.append(f"***LINE:{self.current_line} Illegal character '{char}'")
            pos += 1

        # 添加文件结束标记
        self.tokens.append(Token('EOF', 25, self.current_line))
        return self.tokens, self.errors


