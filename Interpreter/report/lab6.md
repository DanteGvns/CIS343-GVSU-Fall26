# Dante Givens - CIS 343 01 - 12/05/26

## Nios - Lab 6 Control Flow Report

## New Statements

For this lab I added `if`, `while`, and `for` to Nios. An `if` statement runs the block of code if a condition is met and optionally runs the code after an `else` if the condition is not met. A `while` statment repeats and checks its condition before each pass. If the condition starts out false, the body never runs.

### Statement Grammar

```text
statement -> ifStmt | whileStmt | forStmt | showStmt | block | expressionStmt ;
ifStmt    -> "if" "(" expression ")" statement ("else" statement)? ;
whileStmt -> "while" "(" expression ")" statement ;
forStmt   -> "for" "(" (letDecl | expressionStmt | ";") expression? ";" expression? ")" statement ;
```

The parentheses are required. The braces are optional when the body is a single statement. A block counts as one statement, so I can use braces when I need several statements to run together.

### Declarations in an If Body

I kept the rule from Lab 5 that `let` is a declaration, not a statement. After an `if` condition, the parser expects a statement, so it rejects a bare `let` even if the condition is false. Putting braces around the declaration makes the body a block and gives the variable a scope.

### Dangling Else

With two nested `if` statements and only one `else`, Nios pairs the `else` with the nearest unmatched `if`. The outer `if` calls `statement()` to read its body. That call finishes parsing the inner `if`, including its `else`, before it returns. To pair the `else` with the outer `if` instead, I put braces around the inner `if` and write `else` after the closing brace.

### For Statements via Desugaring

Desugaring means translating new syntax into something Nios already knows how to run. The parser turns `for` into a `while`, so I didn't need a separate `ForStatement` in the evaluator. This is the method from `parser.py`:

```python
    def forStatement(self):
        if not self.matchSymbols("LEFT_PAREN"):
            raise self.error("Expected '(' after 'for'.")

        initializer = None
        if self.matchKeyword("LET"):
            initializer = self.letDeclaration()
        elif not self.matchSymbols("SEMICOLON"):
            initializer = self.expressionStatement()

        condition = Literal(True)
        if not self.checkSymbols("SEMICOLON"):
            condition = self.expression()
        if not self.matchSymbols("SEMICOLON"):
            raise self.error("Expected ';' after for condition.")

        increment = None
        if not self.checkSymbols("RIGHT_PAREN"):
            increment = self.expression()
        if not self.matchSymbols("RIGHT_PAREN"):
            raise self.error("Expected ')' after for clauses.")

        body = self.statement()
        if increment is not None:
            body = BlockStatement([body, ExpressionStatement(increment)])
        loop = WhileStatement(condition, body)
        if initializer is not None:
            return BlockStatement([initializer, loop])
        return loop
```

For `for (let i = 0; i < 6; i = i + 1) { show i; }`, the parser builds the equivalent of this:

```text
{
    let i = 0;
    while (i < 6) {
        { show i; }
        i = i + 1;
    }
}
```

The outer block runs the initializer once and keeps `i` local to the loop. The increment goes after the original body, so it updates the loop's `i` even if the body declares its own `i`. If I leave out the condition, the parser uses `true`; if I leave out the increment, it uses the body as written.

### Logical Operators

`and` binds more tightly than `or`. Both short-circuit: `and` skips its right side when the left side is false, and `or` skips its right side when the left side is true.

# Setup

I ran these examples on Windows with Python 3.15.0. Nios does not need any third-party packages. From the repository root:

```powershell
cd Interpreter
```

Run the commands below from that folder. For the REPL examples, run `python src\nios.py` and enter one line at a time.

# Testing

### If and Else

Test File: test\lab6\basicIf.nios

```text
let x = 3;
let y = 2;

if (x > y) {
    show "x > y";
} else {
    show "x !> y";
}
```

Run:
```powershell
python src\nios.py test\lab6\basicIf.nios
```

Output:
```text
x > y
```

### While

Test File: test\lab6\basicWhile.nios

```text
let y = 0;
while (y != 3){
    show y;
    y = y + 1;
}
```

Run:
```powershell
python src\nios.py test\lab6\basicWhile.nios
```

Output:
```text
0
1
2
```

The loop prints `y` before adding `1`. When `y` reaches `3`, the condition is false, so `3` never prints.

### Declaration as the Body of an If

REPL input:
```text
if (true) let score = 85;
if (true) { let score = 85; show score; }
show score;
```

Output:
```text
[line 1] Error at 'let': Use braces around a declaration in a statement body.
85
[line 1] Error at 'score': Undefined variable.
```

The first line fails at `let`. The braced version prints `85`, but the last line can't read `score` outside the block.

### Dangling Else

REPL input:
```text
if (true) if (false) show "then"; else show "else";
```

Output:
```text
else
```

The outer condition is true and the inner one is false, so the inner `else` prints `else`.

Same conditions, this time with braces:

```text
if (true) { if (false) show "then"; } else show "else";
```

This version prints nothing. The outer `if` takes the block, and the inner `if` has no `else`.

### If and While Parenthesis Errors

REPL input:
```text
if true) show 1;
while (false show 2;
```

Output:
```text
[line 1] Error at 'true': Expected '(' after 'if'.
[line 1] Error at 'show': Expected ')' after while condition.
```

The first error points to `true` because `(` should come right after `if`. The second points to `show` because the parser needs `)` before it can start reading the loop body. Both say line 1 because each REPL entry is parsed separately.

## For Statement Tests

### Counting Up

Test File: test\lab6\basicFor.nios

```text
for (let i = 0; i < 6; i = i + 1) {
    show i;
}
```

Run:
```powershell
python src\nios.py test\lab6\basicFor.nios
```

![Counting loop output: 0, 1, 2, 3, 4, and 5 on separate lines.](../test/lab6/BasicForStmtInNisoSS.png)

`i` starts at `0`. Each pass prints `i` first and adds `1` afterward, so the last value printed is `5`.

### Counting Down Without an Increment Clause

Test File: test\lab6\countdownFor.nios

```text
let remaining = 3;
for (; remaining > 0;) {
    show remaining;
    remaining = remaining - 1;
}
show remaining;
```

Run:
```powershell
python src\nios.py test\lab6\countdownFor.nios
```

![Countdown output: 3, 2, 1, and 0 on separate lines.](../test/lab6/countdownForInNiosSS.png)

I left the initializer empty because `remaining` already exists, and I moved the update into the body. The two semicolons still belong in the header. Only `3`, `2`, and `1` come from inside the loop. The final `0` comes from `show remaining;` after the loop.

### For Parenthesis Errors

REPL input:
```text
for ) show 3;
for (; false; 1 show 4;
```

Output:
```text
[line 1] Error at ')': Expected '(' after 'for'.
[line 1] Error at 'show': Expected ')' after for clauses.
```

The first header never opens. In the second one, the parser has read `1` as the increment, but finds `show` where the closing `)` should be.

## Logical Operators

Test File: test\lab6\basicLogical.nios

```text
let x = 85;
let y = true;
show x >= 80 and x < 90 or extraCredit;

if (x > 80 or y == false) {
    show "yippe";
} else {
    show "broken";
}
```

Run:
```powershell
python src\nios.py test\lab6\basicLogical.nios
```

Output:
```text
true
yippe
```

At `85`, both range checks pass, so the first `show` prints `true` without looking up `extraCredit`. The `if` then prints `yippe` because `x > 80`.

## Automated Testing

The Lab 6 unit tests were AI-generated. They run the example files, check which `if` gets an `else`, check declaration scope and parenthesis errors, and compare the desugared `for` tree in parse-only mode. They also check that a loop can run zero times and that a skipped logical operand doesn't change a variable.

Run just Lab 6:
```powershell
python test\lab6\runAllUnitTests.py
```

Result: all 7 tests passed.
