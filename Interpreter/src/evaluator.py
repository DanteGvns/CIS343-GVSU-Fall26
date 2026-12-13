from astPrinter import AstPrinter
from expression import Assign, Binary, Call, Group, Literal, Logical, Unary, Variable
from statement import (
    BlockStatement, ExpressionStatement, FunctionStatement, IfStatement,
    LetStatement, ReturnStatement, ShowStatement, ThrowStatement, WhileStatement,
)

class EvaluationError(Exception):
    #lets nios print evaluation errors without a Python traceback
    pass


class ThrownError(EvaluationError):
    pass


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


def is_truthy(value):
    #nil, false, and zero are false; other values are true
    return value is not None and value != 0


class Evaluator:
    def __init__(self, on_step=None):
        self.on_step = on_step
        self.scopes = [{}]
        self.functions = {}

    def execute(self, statement):
        if isinstance(statement, ExpressionStatement):
            self.evaluate(statement.expression)

        elif isinstance(statement, ShowStatement):
            value = self.evaluate(statement.expression)
            if isinstance(value, str):
                print(value)
            else:
                print(AstPrinter().print(Literal(value)))

        elif isinstance(statement, LetStatement):
            scope = self.scopes[-1]
            name = statement.name
            if name.raw in scope:
                raise self.error(name, "Variable already declared in this scope.")
            value = None
            if statement.initializer is not None:
                value = self.evaluate(statement.initializer)
            scope[name.raw] = value

        elif isinstance(statement, FunctionStatement):
            name = statement.name
            if name.raw in self.functions:
                raise self.error(name, "Function already declared.")
            self.functions[name.raw] = statement

        elif isinstance(statement, ReturnStatement):
            value = None if statement.value is None else self.evaluate(statement.value)
            raise ReturnSignal(value)

        elif isinstance(statement, ThrowStatement):
            message = self.evaluate(statement.message)
            if not isinstance(message, str):
                raise self.error(statement.keyword, "Throw message must be a string.")
            raise self.error(statement.keyword, message, errorType=ThrownError)

        elif isinstance(statement, IfStatement):
            if is_truthy(self.evaluate(statement.condition)):
                self.execute(statement.thenBranch)
            elif statement.elseBranch is not None:
                self.execute(statement.elseBranch)

        elif isinstance(statement, WhileStatement):
            while is_truthy(self.evaluate(statement.condition)):
                self.execute(statement.body)

        elif isinstance(statement, BlockStatement):
            self.scopes.append({})
            try:
                for child in statement.statements:
                    self.execute(child)
            finally:
                self.scopes.pop()

        else:
            raise EvaluationError("Unsupported statement type.")

    def findScope(self, name):
        for scope in reversed(self.scopes):
            if name.raw in scope:
                return scope
        raise self.error(name, "Undefined variable.")

    def evaluateCall(self, expression):
        name = expression.name
        function = self.functions.get(name.raw)
        if function is None:
            raise self.error(name, "Undefined function.")
        if len(expression.arguments) != len(function.parameters):
            raise self.error(
                name,
                f"Expected {len(function.parameters)} arguments but got {len(expression.arguments)}.",
            )

        arguments = [self.evaluate(argument) for argument in expression.arguments]
        localScope = {parameter.raw: value for parameter, value in zip(function.parameters, arguments)}
        callerScopes = self.scopes
        callerStep = self.on_step
        #a top-level function sees globals and its own locals, not its caller's locals
        self.scopes = [callerScopes[0], localScope]
        self.on_step = None
        try:
            for statement in function.body.statements:
                self.execute(statement)
        except ReturnSignal as result:
            return result.value
        except EvaluationError as error:
            raise type(error)(
                f"[line {name.lineNumber}] In call to {name.raw!r} -> {error}"
            ) from None
        except RecursionError:
            raise self.error(name, "Recursion not allowed in Nios.") from None
        finally:
            self.scopes = callerScopes
            self.on_step = callerStep
        return None

    def evaluate(self, expression):
        if isinstance(expression, Literal):
            return expression.value

        if isinstance(expression, Group):
            return self.evaluate(expression.expression)

        if isinstance(expression, Variable):
            value = self.findScope(expression.name)[expression.name.raw]

        elif isinstance(expression, Assign):
            value = self.evaluate(expression.value)
            self.findScope(expression.name)[expression.name.raw] = value

        elif isinstance(expression, Call):
            value = self.evaluateCall(expression)

        elif isinstance(expression, Unary):
            operand = self.evaluate(expression.operand)
            operator = expression.operator
            if operator.symbol == "BANG":
                value = not is_truthy(operand)
            elif operator.symbol == "MINUS":
                if not isinstance(operand, (int, float)):
                    raise self.error(operator, "Operand must be a number.")
                value = -operand
            else:
                raise self.error(operator, "Unsupported operator.")

        elif isinstance(expression, Logical):
            value = self.evaluate(expression.left)
            keyword = expression.operator.keyword
            if (keyword == "AND" and is_truthy(value)) or (keyword == "OR" and not is_truthy(value)):
                value = self.evaluate(expression.right)

        elif isinstance(expression, Binary):
            #post order: finish both sides before applying this operator
            left = self.evaluate(expression.left)
            right = self.evaluate(expression.right)
            operator = expression.operator
            symbol = operator.symbol

            if symbol == "COMMA":
                #both sides were evaluated, but comma returns the right side
                value = right
            elif symbol in ("PLUS", "MINUS", "STAR", "SLASH", "GREATER", "GREATER_EQUAL", "LESS", "LESS_EQUAL"):
                #bool counts as an int in Python, so true works as 1 and false as 0
                if not isinstance(left, (int, float)) or not isinstance(right, (int, float)):
                    raise self.error(operator, "Operands must be numbers.")
                if symbol == "PLUS":
                    value = left + right
                elif symbol == "MINUS":
                    value = left - right
                elif symbol == "STAR":
                    value = left * right
                elif symbol == "SLASH":
                    if right == 0:
                        raise self.error(operator, "Division by zero.")
                    value = left / right
                elif symbol == "GREATER":
                    value = left > right
                elif symbol == "GREATER_EQUAL":
                    value = left >= right
                elif symbol == "LESS":
                    value = left < right
                else:
                    value = left <= right
            elif symbol in ("EQUAL_EQUAL", "BANG_EQUAL"):
                if isinstance(left, bool) and isinstance(right, (int, float)):
                    right = is_truthy(right)
                elif isinstance(right, bool) and isinstance(left, (int, float)):
                    left = is_truthy(left)
                value = left == right
                if symbol == "BANG_EQUAL":
                    value = not value
            else:
                raise self.error(operator, "Unsupported operator.")

        else:
            raise EvaluationError("Unsupported expression type.")

        #report the finished node for -a without changing its value or the original tree
        if self.on_step is not None:
            self.on_step(expression, value)
        return value


    def error(self, operator, message, *, errorType=EvaluationError):
        return errorType(
            f"[line {operator.lineNumber}] Error at {repr(operator.raw)}: {message}"
        )


class TracePrinter(AstPrinter):
    def __init__(self):
        #remember evaluated nodes separately so the original AST stays intact
        self.reduced = {}


    def print(self, expression):
        if expression in self.reduced:
            value = self.reduced[expression]
            if isinstance(value, float):
                #round only the displayed text, not the number used in later calculations
                text = f"{value:.3f}".rstrip("0").rstrip(".")
            else:
                text = super().print(Literal(value))
            return f"({text})"
        return super().print(expression)