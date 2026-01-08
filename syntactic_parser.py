from typing import List, Optional
from common import CODE_NAMES, Token


class SymbolTable:
    """简易符号表。

    维护两类条目：
    - variables: 变量与形参（含所属过程、种类、类型、层次、相对地址）
    - procedures: 过程/函数（含类型、层次、变量区间起止地址）
    """
    def __init__(self):
        self.variables: List[dict] = []
        self.procedures: List[dict] = []
        self.current_proc = 'main'
        self.current_level = 0
        self.var_count = 0

    def add_variable(self, vname: str, vkind: int, vtype: str, vlev: int):
        self.variables.append({
            'vname': vname, 'vproc': self.current_proc, 'vkind': vkind,
            'vtype': vtype, 'vlev': vlev, 'vadr': self.var_count
        })
        self.var_count += 1

    def add_procedure(self, pname: str, ptype: str, plev: int):
        """登记过程，并切换当前过程/层次上下文。"""
        fadr = len(self.variables)
        self.procedures.append({
            'pname': pname, 'ptype': ptype, 'plev': plev, 'fadr': fadr, 'ladr': fadr - 1
        })
        self.current_proc = pname
        self.current_level = plev

    def update_procedure_ladr(self, pname: str, ladr: int):
        """在过程结束时回填变量结束地址。"""
        for proc in self.procedures:
            if proc['pname'] == pname:
                proc['ladr'] = ladr
                break

    def write_var(self, filename: str):
        """将变量表以人类可读格式写入文件。"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("变量名 所属过程 分类 类型 层次 地址\n")
            for var in self.variables:
                f.write(f"{var['vname']} {var['vproc']} {var['vkind']} {var['vtype']} {var['vlev']} {var['vadr']}\n")

    def write_pro(self, filename: str):
        """将过程表以人类可读格式写入文件。"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("过程名 类型 层次 变量起始地址 变量结束地址\n")
            for proc in self.procedures:
                f.write(f"{proc['pname']} {proc['ptype']} {proc['plev']} {proc['fadr']} {proc['ladr']}\n")


class Parser:
    def __init__(self, tokens: List[Token]):
        # 词法已产出的换行记号（code=24）在语法阶段不参与匹配。
        self.tokens = [t for t in tokens if t.code != 24]
        self.pos = 0
        self.errors: List[str] = []
        self.symtab = SymbolTable()
        self.lookahead: Optional[Token] = None
        self.next_token()
        self.symtab.add_procedure('main', 'program', 0)

    def next_token(self):
        """前移一个记号并更新预读（lookahead）。到达末尾后置为 None。"""
        if self.pos < len(self.tokens):
            self.lookahead = self.tokens[self.pos]
            self.pos += 1
        else:
            self.lookahead = None

    def expect(self, expected_code: int) -> bool:
        """匹配期望的记号种类码，成功则前移，否则记录错误信息。"""
        if self.lookahead and self.lookahead.code == expected_code:
            self.next_token()
            return True
        else:
            actual = self.lookahead.lexeme if self.lookahead else 'EOF'
            expected_name = CODE_NAMES.get(expected_code, str(expected_code))
            line = self.lookahead.line if self.lookahead else 0
            self.errors.append(f"***LINE:{line} Expected {expected_name}, found {actual}")
            return False

    def recover_to(self, sync_codes: List[int]):
        """错误恢复：跳过记号直到遇到同步符号集合中的任意一个。"""
        while self.lookahead and self.lookahead.code not in sync_codes:
            self.next_token()

    def parse_program(self):
        """入口：匹配完整程序单元。"""
        if not self.expect(1):  # begin
            self.recover_to([2, 25])  # 同步到 end 或 EOF。
            return False

        self.parse_declaration_list()
        self.parse_statement_list()

        if not self.expect(2):  # end
            self.recover_to([25])  # 同步到 EOF。
            return False

        return True

    def parse_declaration_list(self):
        """零个或多个声明语句，分号可选分隔。"""
        while self.lookahead and self.lookahead.code == 3:  # integer
            if not self.parse_declaration():
                break

            # 可选的分号
            if self.lookahead and self.lookahead.code == 23:  # ;
                self.expect(23)

    def parse_declaration(self):
        """变量或函数声明。

        - 变量：integer identifier。
        - 函数：integer function fname '(' param ')' ';'? func_body。
        """
        if not self.expect(3):  # integer
            return False

        if self.lookahead and self.lookahead.code == 7:  # function
            return self.parse_function_declaration()
        elif self.lookahead and self.lookahead.code == 10:  # identifier
            idn = self.lookahead.lexeme
            self.expect(10)
            self.symtab.add_variable(idn, 0, 'integer', self.symtab.current_level)
            return True
        else:
            self.errors.append(
                f"***LINE:{self.lookahead.line if self.lookahead else 0} Expected identifier or 'function'")
            return False

    def parse_function_declaration(self):
        """函数声明头与体。当前仅支持一个整型形参。"""
        if not self.expect(7):  # function
            return False

        if self.lookahead and self.lookahead.code == 10:  # function name
            pname = self.lookahead.lexeme
            self.expect(10)
            self.symtab.add_procedure(pname, 'integer', self.symtab.current_level + 1)
        else:
            self.errors.append(f"***LINE:{self.lookahead.line if self.lookahead else 0} Expected function name")
            return False

        if not self.expect(21):  # (
            self.recover_to([23, 1, 25])  # 同步到 ';'、begin 或 EOF。
            return False

        if self.lookahead and self.lookahead.code == 10:  # parameter
            idn = self.lookahead.lexeme
            self.expect(10)
            self.symtab.add_variable(idn, 1, 'integer', self.symtab.current_level)
        else:
            self.errors.append(f"***LINE:{self.lookahead.line if self.lookahead else 0} Expected parameter name")

        if not self.expect(22):  # )
            self.recover_to([23, 1, 25])
            return False

        # 可选的分号。
        if self.lookahead and self.lookahead.code == 23:  # ;
            self.expect(23)

        return self.parse_function_body()

    def parse_function_body(self):
        """函数体：局部声明与可执行语句块。"""
        if not self.expect(1):  # begin
            self.recover_to([2, 25])
            return False

        self.parse_declaration_list()
        self.parse_statement_list()

        if not self.expect(2):  # end
            self.recover_to([25])
            return False

        # 更新过程的范围
        self.symtab.update_procedure_ladr(self.symtab.current_proc, len(self.symtab.variables) - 1)
        # 返回到外层过程
        self.symtab.current_proc = 'main'
        self.symtab.current_level = 0
        return True

    def parse_statement_list(self):
        """一个或多个可执行语句，分号可选分隔。"""
        while self.lookahead and self.lookahead.code in [8, 9, 10, 4]:  # read, write, identifier, if
            self.parse_statement()

            # 可选的分号。
            if self.lookahead and self.lookahead.code == 23:  # ;
                self.expect(23)
            else:
                break

    def parse_statement(self):
        """分派具体的可执行语句类型。"""
        if not self.lookahead:
            return

        code = self.lookahead.code
        if code == 8:  # read
            self.parse_read_statement()
        elif code == 9:  # write
            self.parse_write_statement()
        elif code == 10:  # identifier
            self.parse_assignment()
        elif code == 4:  # if
            self.parse_if_statement()
        else:
            self.errors.append(f"***LINE:{self.lookahead.line} Invalid statement")

    def parse_read_statement(self):
        """读入语句：read '(' identifier ')'。"""
        self.expect(8)  # read
        self.expect(21)  # (
        if self.lookahead and self.lookahead.code == 10:  # identifier
            self.expect(10)
        self.expect(22)  # )

    def parse_write_statement(self):
        """输出语句：write '(' identifier ')'。"""
        self.expect(9)  # write
        self.expect(21)  # (
        if self.lookahead and self.lookahead.code == 10:  # identifier
            self.expect(10)
        self.expect(22)  # )

    def parse_assignment(self):
        """赋值语句：identifier ':=' arith_expr。"""
        if self.lookahead and self.lookahead.code == 10:  # identifier
            self.expect(10)
        self.expect(20)  # :=
        self.parse_arithmetic_expression()

    def parse_if_statement(self):
        """条件语句：if cond_expr then stmt (';'? else stmt)?。

        允许 then 分支后紧跟可选分号，以兼容 "then S; else T" 的写法。
        """
        self.expect(4)  # if
        self.parse_condition()
        self.expect(5)  # then
        self.parse_statement()
        # 允许 then 分支后的可选分号（例如：then stmt; else stmt）。
        if self.lookahead and self.lookahead.code == 23:  # ;
            self.expect(23)
        if self.lookahead and self.lookahead.code == 6:  # else
            self.expect(6)
            self.parse_statement()

    def parse_condition(self):
        """条件表达式：算术表达式 + 关系运算符 + 算术表达式。"""
        self.parse_arithmetic_expression()
        if self.lookahead and self.lookahead.code in [12, 13, 14, 15, 16, 17]:  # relational operators
            self.expect(self.lookahead.code)
        else:
            self.errors.append(f"***LINE:{self.lookahead.line if self.lookahead else 0} Expected relational operator")
            return

        self.parse_arithmetic_expression()

    def parse_arithmetic_expression(self):
        """算术表达式：项以 '-' 连接。"""
        self.parse_term()
        while self.lookahead and self.lookahead.code == 18:  # -
            self.expect(18)
            self.parse_term()

    def parse_term(self):
        """项：因子以 '*' 连接。"""
        self.parse_factor()
        while self.lookahead and self.lookahead.code == 19:  # *
            self.expect(19)
            self.parse_factor()

    def parse_factor(self):
        """因子：标识符、常数、括号表达式或函数调用。"""
        if not self.lookahead:
            self.errors.append("Unexpected end of file in factor")
            return

        code = self.lookahead.code
        if code == 10:  # identifier
            # 检查是否是函数调用
            next_pos = self.pos
            if next_pos < len(self.tokens) and self.tokens[next_pos].code == 21:  # (
                # 函数调用
                self.expect(10)
                self.expect(21)
                self.parse_arithmetic_expression()
                self.expect(22)
            else:
                self.expect(10)
        elif code == 11:  # constant
            self.expect(11)
        elif code == 21:  # (
            self.expect(21)
            self.parse_arithmetic_expression()
            self.expect(22)
        else:
            self.errors.append(f"***LINE:{self.lookahead.line} Invalid factor")

    def parse(self) -> List[str]:
        """执行完整语法分析流程，返回错误列表（若无错误则为空）。"""
        try:
            self.parse_program()
            # 检查是否消耗了所有token
            if self.lookahead and self.lookahead.code != 25:  # EOF
                self.errors.append(f"***LINE:{self.lookahead.line} Extra tokens after program: {self.lookahead.lexeme}")
        except Exception as e:
            self.errors.append(f"***LINE:{self.lookahead.line if self.lookahead else 0} Parsing error: {str(e)}")

        return self.errors


