import json

from expression import Assign, Binary, Call, Group, Literal, Unary, Variable
from statement import (
    BlockStatement, ExpressionStatement, FunctionStatement, IfStatement,
    LetStatement, ReturnStatement, ShowStatement, ThrowStatement, WhileStatement,
)

class AstPrinter:
    def print(self, expression):
        if isinstance(expression, ExpressionStatement):
            return self.parenthesize("expr", expression.expression)

        if isinstance(expression, ShowStatement):
            return self.parenthesize("show", expression.expression)

        if isinstance(expression, LetStatement):
            name = "let " + expression.name.raw
            if expression.initializer is None:
                return self.parenthesize(name)
            return self.parenthesize(name, expression.initializer)

        if isinstance(expression, FunctionStatement):
            parameters = " ".join(["params"] + [parameter.raw for parameter in expression.parameters])
            return self.parenthesize(f"fx {expression.name.raw} ({parameters})", expression.body)

        if isinstance(expression, ReturnStatement):
            if expression.value is None:
                return self.parenthesize("return")
            return self.parenthesize("return", expression.value)

        if isinstance(expression, ThrowStatement):
            return self.parenthesize("throw", expression.message)

        if isinstance(expression, BlockStatement):
            return self.parenthesize("block", *expression.statements)

        if isinstance(expression, IfStatement):
            if expression.elseBranch is None:
                return self.parenthesize("if", expression.condition, expression.thenBranch)
            return self.parenthesize("if", expression.condition, expression.thenBranch, expression.elseBranch)

        if isinstance(expression, WhileStatement):
            return self.parenthesize("while", expression.condition, expression.body)

        if isinstance(expression, Variable):
            return expression.name.raw

        if isinstance(expression, Assign):
            return self.parenthesize("= " + expression.name.raw, expression.value)

        if isinstance(expression, Call):
            return self.parenthesize("call " + expression.name.raw, *expression.arguments)

        #use the operator text instead of the full token output
        if isinstance(expression, Binary):
            return self.parenthesize(
                expression.operator.raw, expression.left, expression.right
            )

        if isinstance(expression, Unary):
            return self.parenthesize(expression.operator.raw, expression.operand)

        if isinstance(expression, Group):
            return self.parenthesize("group", expression.expression)

        if isinstance(expression, Literal):
            value = expression.value

            #use the Nios names instead of Python's None, True, and False
            if value is None:
                return "nil"

            #check bool first since Python also treats it as a number
            if isinstance(value, bool):
                return "true" if value else "false"

            if isinstance(value, (int, float)):
                return str(value)

            if isinstance(value, str):
                #keep quotes around words and show newlines without breaking the output
                return json.dumps(value)

            raise TypeError("Unsupported literal type.")

        raise TypeError("Unsupported expression type.")


    def parenthesize(self, name, *expressions):
        parts = [name]

        #print each child first so nested expressions keep their parentheses
        for expression in expressions:
            parts.append(self.print(expression))

        return "(" + " ".join(parts) + ")"
