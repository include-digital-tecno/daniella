# DaniellaInterpreter.py
import re
import sys
import random
import math

# Класс для представления токенов
class Token:
    def __init__(self, type, value):
        self.type = type
        self.value = value

    def __repr__(self):
        return f"Token({self.type}, {repr(self.value)})"

# Класс для лексического анализа
class Lexer:
    def __init__(self, source_code):
        self.source_code = source_code
        self.tokens = []
        self.position = 0

    def tokenize(self):
        # Регулярное выражение для всех токенов
        token_specifications = [
            ('STRING', r'"[^"]*"'),
            ('NUMBER', r'\d+(\.\d+)?'),
            ('KEYWORD', r'var|print|if|else|for|while|true|false|not|func|return'),
            ('MODULE', r'hash\.start|hash\.end|file\..*|string\..*|array\..*|sys\..*|math\..*'),
            ('OPERATOR', r'==|!=|>=|<=|>|<|\+|-|\*|/|%|=|\|\||&&'),
            ('PARENTHESIS', r'\(|\)'),
            ('BRACKET', r'\{|\}'),
            ('COMMA', r','),
            ('SEMICOLON', r';'),
            ('IDENTIFIER', r'[a-zA-Z_]\w*'),
            ('WHITESPACE', r'\s+'),
        ]
        
        token_regex = '|'.join(f'(?P<{name}>{pattern})' for name, pattern in token_specifications)
        
        for match in re.finditer(token_regex, self.source_code):
            token_type = match.lastgroup
            token_value = match.group(token_type)
            if token_type == 'WHITESPACE':
                continue
            if token_type == 'STRING':
                self.tokens.append(Token(token_type, token_value[1:-1]))
            elif token_type in ['KEYWORD', 'MODULE']:
                self.tokens.append(Token(token_type, token_value))
            elif token_type == 'NUMBER':
                if '.' in token_value:
                    self.tokens.append(Token(token_type, float(token_value)))
                else:
                    self.tokens.append(Token(token_type, int(token_value)))
            else:
                self.tokens.append(Token(token_type, token_value))
        
        return self.tokens

# Класс для интерпретации токенов
class Interpreter:
    def __init__(self, tokens):
        self.tokens = tokens
        self.variables = {}
        self.arrays = {}
        self.functions = {}
        self.position = 0

    def interpret(self):
        output = []
        while self.position < len(self.tokens):
            token = self.tokens[self.position]
            if token.type == 'KEYWORD':
                if token.value == 'var':
                    self.handle_variable_declaration()
                elif token.value == 'print':
                    self.handle_print(output)
                elif token.value == 'if':
                    self.handle_if(output)
                elif token.value == 'while':
                    self.handle_while(output)
                elif token.value == 'func':
                    self.handle_function_declaration()
            elif token.type == 'MODULE':
                self.handle_module_command(output)
            elif token.type == 'IDENTIFIER' and self.tokens[self.position + 1].value == '(':
                # Вызов функции, если это не var и не print
                self.handle_function_call(output)
            else:
                self.position += 1
        return "".join(output)

    def evaluate_expression(self, output=None):
        token = self.tokens[self.position]
        if token.type == 'NUMBER':
            self.position += 1
            return token.value
        elif token.type == 'STRING':
            self.position += 1
            return token.value
        elif token.type == 'KEYWORD' and token.value in ['true', 'false']:
            self.position += 1
            return token.value == 'true'
        elif token.type == 'IDENTIFIER':
            var_name = token.value
            self.position += 1
            if var_name in self.variables:
                return self.variables[var_name]
            elif var_name in self.arrays:
                return self.arrays[var_name]
            elif var_name in self.functions and self.tokens[self.position].value == '(':
                # Вызов функции внутри выражения
                return self.handle_function_call(output)
            return None
        elif token.type == 'MODULE':
            return self.handle_module_command(output, True)
        
        return None

    def handle_variable_declaration(self):
        self.position += 1 # skip 'var'
        var_name = self.tokens[self.position].value
        self.position += 2 # skip identifier and '='
        
        value = self.evaluate_expression()
        
        self.variables[var_name] = value
        self.position += 1 # skip ';'

    def handle_print(self, output):
        self.position += 2 # skip 'print' and '('
        
        parts = []
        while self.tokens[self.position].value != ')':
            if self.tokens[self.position].value == '+':
                self.position += 1
                continue
            value = self.evaluate_expression(output)
            parts.append(str(value))
        
        output.append("".join(parts) + "\n")
        self.position += 2 # skip ')' and ';'

    def handle_module_command(self, output, return_value=False):
        command = self.tokens[self.position].value
        self.position += 2 # skip command and '('
        
        args = []
        while self.tokens[self.position].value != ')':
            if self.tokens[self.position].value == ',':
                self.position += 1
                continue
            args.append(self.evaluate_expression())
        
        self.position += 1 # skip ')'

        # --- Команды из модуля `string` ---
        if command == 'string.length':
            result = len(args[0]) if isinstance(args[0], str) else 0
            if return_value: return result
        elif command == 'string.upper':
            result = args[0].upper() if isinstance(args[0], str) else args[0]
            if return_value: return result
        elif command == 'string.lower':
            result = args[0].lower() if isinstance(args[0], str) else args[0]
            if return_value: return result
        elif command == 'string.reverse':
            result = args[0][::-1] if isinstance(args[0], str) else args[0]
            if return_value: return result
        elif command == 'string.split':
            if isinstance(args[0], str):
                delimiter = args[1] if len(args) > 1 else ' '
                result = args[0].split(delimiter)
            else:
                result = []
            if return_value: return result
        elif command == 'string.join':
            if isinstance(args[0], list) and isinstance(args[1], str):
                result = args[1].join(map(str, args[0]))
            else:
                result = ""
            if return_value: return result
        elif command == 'string.contains':
            result = args[1] in args[0] if isinstance(args[0], str) and isinstance(args[1], str) else False
            if return_value: return result
        elif command == 'string.is_digit':
            result = args[0].isdigit() if isinstance(args[0], str) else False
            if return_value: return result
        elif command == 'string.replace':
            if isinstance(args[0], str) and isinstance(args[1], str) and isinstance(args[2], str):
                result = args[0].replace(args[1], args[2], 1)
            else:
                result = args[0]
            if return_value: return result
        elif command == 'string.replace_all':
            if isinstance(args[0], str) and isinstance(args[1], str) and isinstance(args[2], str):
                result = args[0].replace(args[1], args[2])
            else:
                result = args[0]
            if return_value: return result

        # --- Команды из модуля `array` ---
        elif command == 'array.new':
            size = args[0] if isinstance(args[0], int) else 0
            result = [None] * size
            if return_value: return result
        elif command == 'array.length':
            result = len(args[0]) if isinstance(args[0], list) else 0
            if return_value: return result
        elif command == 'array.get':
            if isinstance(args[0], list) and isinstance(args[1], int) and 0 <= args[1] < len(args[0]):
                result = args[0][args[1]]
            else:
                result = None
            if return_value: return result
        elif command == 'array.add':
            if isinstance(args[0], list):
                args[0].append(args[1])
            self.position += 1 # skip ';'
            return
        elif command == 'array.remove':
            if isinstance(args[0], list) and isinstance(args[1], int) and 0 <= args[1] < len(args[0]):
                args[0].pop(args[1])
            self.position += 1 # skip ';'
            return
        elif command == 'array.set':
            if isinstance(args[0], list) and isinstance(args[1], int) and 0 <= args[1] < len(args[0]):
                args[0][args[1]] = args[2]
            self.position += 1 # skip ';'
            return
        elif command == 'array.sort':
            if isinstance(args[0], list):
                args[0].sort()
            self.position += 1 # skip ';'
            return
        elif command == 'array.pop':
            result = None
            if isinstance(args[0], list) and args[0]:
                result = args[0].pop()
            if return_value: return result
        elif command == 'array.find':
            result = -1
            if isinstance(args[0], list) and args[1] in args[0]:
                result = args[0].index(args[1])
            if return_value: return result
        elif command == 'array.slice':
            if isinstance(args[0], list) and isinstance(args[1], int) and isinstance(args[2], int):
                result = args[0][args[1]:args[2]]
            else:
                result = []
            if return_value: return result
            
        # --- Команды из модуля `math` ---
        elif command == 'math.abs':
            result = abs(args[0]) if isinstance(args[0], (int, float)) else args[0]
            if return_value: return result
        elif command == 'math.pi':
            result = math.pi
            if return_value: return result
        elif command == 'math.e':
            result = math.e
            if return_value: return result
        elif command == 'math.ceil':
            result = math.ceil(args[0]) if isinstance(args[0], (int, float)) else args[0]
            if return_value: return result
        elif command == 'math.floor':
            result = math.floor(args[0]) if isinstance(args[0], (int, float)) else args[0]
            if return_value: return result

        # --- Команды из модуля `sys` ---
        elif command == 'sys.exit':
            if output is not None:
                output.append("Программа завершена по команде sys.exit.\n")
            sys.exit(0)
        elif command == 'sys.exec':
            import subprocess
            try:
                command_to_exec = args[0]
                result = subprocess.run(command_to_exec, shell=True, capture_output=True, text=True)
                if output is not None:
                    output.append(f"Вывод команды '{command_to_exec}':\n")
                    output.append(result.stdout)
                    if result.stderr:
                        output.append(f"ОШИБКА: {result.stderr}\n")
            except Exception as e:
                if output is not None:
                    output.append(f"ОШИБКА выполнения команды: {e}\n")
            self.position += 1 # skip ';'
            return

        self.position += 1 # skip ';'

    def handle_if(self, output):
        self.position += 2  # skip 'if' and '('
        condition_start = self.position
        
        while self.tokens[self.position].value != ')':
            self.position += 1
        
        condition_end = self.position
        self.position += 2  # skip ')' and '{'

        # Пока не реализовано:
        # Interpreter(self.tokens[condition_start:condition_end]).evaluate_condition()
        
        while self.tokens[self.position].value != '}':
            self.position += 1
        
        self.position += 1  # skip '}'

    def handle_while(self, output):
        self.position += 2  # skip 'while' and '('
        condition_start = self.position
        
        while self.tokens[self.position].value != ')':
            self.position += 1
        
        condition_end = self.position
        self.position += 2  # skip ')' and '{'

        # Пока не реализовано:
        # while Interpreter(self.tokens[condition_start:condition_end]).evaluate_condition():
        
        while self.tokens[self.position].value != '}':
            self.position += 1
        
        self.position += 1 # skip '}'

    def handle_function_declaration(self):
        self.position += 1 # skip 'func'
        func_name = self.tokens[self.position].value
        self.position += 2 # skip name and '('

        # Получаем параметры функции
        params = []
        while self.tokens[self.position].value != ')':
            params.append(self.tokens[self.position].value)
            self.position += 1
            if self.tokens[self.position].value == ',':
                self.position += 1
        
        self.position += 2 # skip ')' and '{'
        
        # Записываем позицию начала и конца тела функции
        start_body = self.position
        while self.tokens[self.position].value != '}':
            self.position += 1
        end_body = self.position
        
        self.position += 1 # skip '}'
        
        self.functions[func_name] = {
            'params': params,
            'start': start_body,
            'end': end_body
        }

    def handle_function_call(self, output=None):
        func_name = self.tokens[self.position].value
        self.position += 2 # skip name and '('

        # Получаем аргументы вызова
        args = []
        while self.tokens[self.position].value != ')':
            if self.tokens[self.position].value == ',':
                self.position += 1
                continue
            args.append(self.evaluate_expression())
        
        self.position += 1 # skip ')'
        
        func_data = self.functions.get(func_name)
        if func_data is None:
            if output:
                output.append(f"ОШИБКА: Функция '{func_name}' не найдена.\n")
            return None

        # Сохраняем текущее состояние интерпретатора
        original_position = self.position
        original_variables = self.variables.copy()

        # Создаем новый локальный контекст для переменных
        self.variables = {}
        for i, param_name in enumerate(func_data['params']):
            self.variables[param_name] = args[i] if i < len(args) else None

        # Интерпретируем тело функции
        self.position = func_data['start']
        return_value = None
        while self.position < func_data['end']:
            token = self.tokens[self.position]
            if token.type == 'KEYWORD' and token.value == 'return':
                self.position += 1
                return_value = self.evaluate_expression()
                break # Выходим из цикла после return
            
            # Вложенный интерпретатор для обработки команд внутри функции
            interpreter_sub = Interpreter(self.tokens[self.position:func_data['end']])
            interpreter_sub.variables = self.variables.copy()
            interpreter_sub.arrays = self.arrays.copy()
            interpreter_sub.functions = self.functions.copy()
            output.append(interpreter_sub.interpret())
            
            # Обновляем состояние после выполнения вложенного интерпретатора
            self.variables.update(interpreter_sub.variables)
            self.arrays.update(interpreter_sub.arrays)
            self.position = func_data['end']
            
        # Восстанавливаем предыдущее состояние
        self.position = original_position
        self.variables = original_variables
        self.position += 1 # skip ';'

        return return_value

def run_code(code):
    lexer = Lexer(code)
    tokens = lexer.tokenize()
    interpreter = Interpreter(tokens)
    return interpreter.interpret()

if __name__ == '__main__':
    code_to_run = """
hash.start;

// Создаем нашу первую функцию!
func add(a, b) {
    var result = a + b;
    return result;
}

var x = 5;
var y = 10;
var sum = add(x, y);

print("Сумма x и y: " + sum);

hash.end;
"""
    print(run_code(code_to_run))
