# --- start AI code --
import subprocess
import sys
import unittest
from pathlib import Path


INTERPRETER_FOLDER = Path(__file__).resolve().parents[1]
NIOS_FILE = INTERPRETER_FOLDER / "src" / "nios.py"
MIDTERM_FILE = INTERPRETER_FOLDER / "test" / "lab3" / "testFiles" / "midtermExample.nios"


class EndToEndTestCase(unittest.TestCase):
    def runNios(self, arguments=(), userInput=""):
        result = subprocess.run(
            [sys.executable, "-B", str(NIOS_FILE), *map(str, arguments)],
            cwd=INTERPRETER_FOLDER,
            input=userInput,
            text=True,
            capture_output=True,
            timeout=10
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return result.stdout


    def testMidtermExpressionAllModes(self):
        source = "show 1 + 2 / 3 * 4 == 23;\n"
        cases = [
            ((), "false\n"),
            (("-s",), "SHOW NUM ADD NUM DIV NUM MUL NUM EQ NUM SEMICOLON\n"),
            (("-p",), "(show (== (+ 1 (* (/ 2 3) 4)) 23))\n"),
            (("-a",),
             "show 1 + 2 / 3 * 4 == 23;\n"
             "(show (== (+ 1 (* (/ 2 3) 4)) 23))\n"
             "(show (== (+ 1 (* (0.667) 4)) 23))\n"
             "(show (== (+ 1 (2.667)) 23))\n"
             "(show (== (3.667) 23))\n"
             "(show (false))\n"
             "false\n"),
        ]
        for flags, expected in cases:
            with self.subTest(flags=flags):
                self.assertEqual(
                    self.runNios(flags, source), "REPL mode\n" + expected
                )


    def testInteractiveRecovery(self):
        source = (
            "show 1 + 2;\n@\n1 +\nshow 1 / 0;\n"
            "show (3 + 4) * 2;\nshow true == 1;\nshow false == 0;\n"
            "show !0;\nshow !-2;\n"
        )
        expected = (
            "REPL mode\n"
            "3\n"
            "[line 1] Error: Unexpected character '@'.\n"
            "[line 1] Error at end of input: Expected an expression.\n"
            "[line 1] Error at '/': Division by zero.\n"
            "14\ntrue\ntrue\ntrue\nfalse\n"
        )
        self.assertEqual(self.runNios(userInput=source), expected)


    def testIfAndWhile(self):
        source = (
            "let n = 2; while (n) { let current = n; show current; n = n - 1; }\n"
            "while (n) show missing;\n"
            "if (true) if (false) show missing; else show \"inner\";\n"
            "if (false) { if (true) show missing; } else show \"outer\";\n"
        )
        self.assertEqual(self.runNios(userInput=source), "REPL mode\n2\n1\ninner\nouter\n")


    def testForScopeAndOptionalClauses(self):
        source = (
            "let i = 5; for (let i = 0; i < 2; i = i + 1) show i; show i;\n"
            "for (i = 2; i; ) { show i; i = i - 1; }\n"
        )
        self.assertEqual(self.runNios(userInput=source), "REPL mode\n0\n1\n5\n2\n1\n")


    def testForDesugaring(self):
        source = "for (;;) show 1;\nfor (let i = 1; i; i = 0) show i;\n"
        expected = (
            "REPL mode\n(while true (show 1))\n"
            "(block (let i 1) (while i (block (show i) (expr (= i 0)))))\n"
        )
        self.assertEqual(self.runNios(("-p",), source), expected)


    def testForParentheses(self):
        source = "for true;\nfor (; false; 1 show 2;\n"
        expected = (
            "REPL mode\n"
            "[line 1] Error at 'true': Expected '(' after 'for'.\n"
            "[line 1] Error at 'show': Expected ')' after for clauses.\n"
        )
        self.assertEqual(self.runNios(userInput=source), expected)


    def testLogicalOperators(self):
        source = (
            "show true or false and missing;\n"
            "show 0 and missing;\n"
            "let result; result = nil or 2 == 2 and \"ready\"; show result;\n"
            "show \"\" or missing;\n"
        )
        self.assertEqual(self.runNios(userInput=source), "REPL mode\ntrue\n0\nready\n\n")


    def testControlFlowSyntaxErrors(self):
        source = (
            "if (true) let x = 1;\n"
            "if true) show 1;\n"
            "while (false show 2;\n"
        )
        expected = (
            "REPL mode\n"
            "[line 1] Error at 'let': Use braces around a declaration in a statement body.\n"
            "[line 1] Error at 'true': Expected '(' after 'if'.\n"
            "[line 1] Error at 'show': Expected ')' after while condition.\n"
        )
        self.assertEqual(self.runNios(userInput=source), expected)


    def testOutputModesStopAtTheirStage(self):
        self.assertEqual(
            self.runNios(("-s",), "1 +\n"),
            "REPL mode\nNUM ADD\n"
        )
        self.assertEqual(
            self.runNios(("-p",), "1 / 0;\n"),
            "REPL mode\n(expr (/ 1 0))\n"
        )


    def testTraceDoesNotRoundCalculation(self):
        self.assertEqual(
            self.runNios(("-a",), "show 2 / 3 * 3 == 2;\n"),
            "REPL mode\n"
            "show 2 / 3 * 3 == 2;\n"
            "(show (== (* (/ 2 3) 3) 2))\n"
            "(show (== (* (0.667) 3) 2))\n"
            "(show (== (2) 2))\n"
            "(show (true))\n"
            "true\n"
        )


    def testRejectsConflictingFlags(self):
        self.assertEqual(
            self.runNios((MIDTERM_FILE, "-p", "-s")),
            "Error: use only one of -a, -p, or -s.\n"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
# --- end AI code --