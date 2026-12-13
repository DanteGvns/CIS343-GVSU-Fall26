class Statement:
    pass


class ExpressionStatement(Statement):
    def __init__(self, expression):
        self.expression = expression


class ShowStatement(Statement):
    def __init__(self, expression):
        self.expression = expression


class LetStatement(Statement):
    def __init__(self, name, initializer):
        self.name = name
        self.initializer = initializer


class BlockStatement(Statement):
    def __init__(self, statements):
        self.statements = statements


class IfStatement(Statement):
    def __init__(self, condition, thenBranch, elseBranch):
        self.condition = condition
        self.thenBranch = thenBranch
        self.elseBranch = elseBranch


class WhileStatement(Statement):
    def __init__(self, condition, body):
        self.condition = condition
        self.body = body


class FunctionStatement(Statement):
    def __init__(self, name, parameters, body):
        self.name = name
        self.parameters = parameters
        self.body = body


class ReturnStatement(Statement):
    def __init__(self, value):
        self.value = value


class ThrowStatement(Statement):
    def __init__(self, keyword, message):
        self.keyword = keyword
        self.message = message