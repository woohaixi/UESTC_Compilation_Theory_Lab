import os
from typing import List
from lexer import Lexer
from syntactic_parser import Parser


def write_dyd(tokens, filename: str):
    # 确保输出目录存在
    os.makedirs('output', exist_ok=True)
    output_path = os.path.join('output', filename)
    with open(output_path, 'w', encoding='utf-8') as f:
        for token in tokens:
            f.write(f"{token.lexeme} {token.code}\n")


def write_err(errors: List[str], filename: str):
    # 确保输出目录存在
    os.makedirs('output', exist_ok=True)
    output_path = os.path.join('output', filename)
    with open(output_path, 'w', encoding='utf-8') as f:
        for err in errors:
            f.write(err + '\n')


def process_file(input_file: str, prefix: str):
    print(f"Processing {input_file}...")

    lexer = Lexer(input_file)
    tokens, lex_errors = lexer.run()

    dyd_file = f"{prefix}.dyd"
    err_file = f"{prefix}.err"
    write_dyd(tokens, dyd_file)
    write_err(lex_errors, err_file)

    print(f"Lexical analysis: {len(tokens)} tokens, {len(lex_errors)} errors")

    parser = Parser(tokens)
    syn_errors = parser.parse()

    all_errors = lex_errors + syn_errors
    write_err(all_errors, err_file)

    var_file = f"{prefix}.var"
    pro_file = f"{prefix}.pro"
    parser.symtab.write_var(os.path.join('output', var_file))
    parser.symtab.write_pro(os.path.join('output', pro_file))

    print(f"Syntax analysis: {len(syn_errors)} errors")
    print(f"Total errors: {len(all_errors)}")
    print(f"Variables: {len(parser.symtab.variables)}")
    print(f"Procedures: {len(parser.symtab.procedures)}")
    print()


if __name__ == "__main__":
    test_files = ["test1.txt", "test2.txt"]

    for test_file in test_files:
        input_path = os.path.join('input', test_file)
        if os.path.exists(input_path):
            prefix = test_file.replace('.txt', '')
            process_file(input_path, prefix)
        else:
            print(f"Warning: {input_path} not found, skipping...")


