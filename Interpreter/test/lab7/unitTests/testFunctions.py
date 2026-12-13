import subprocess
import sys
import unittest
from pathlib import Path


LAB_FOLDER = Path(__file__).resolve().parents[1]
NIOS_FILE = LAB_FOLDER.parents[1] / "src" / "nios.py"


class FunctionTestCase(unittest.TestCase):
    def runNios(self, *arguments, userInput=""):
        result = subprocess.run(
            [sys.executable, "-B", str(NIOS_FILE), *map(str, arguments)],
            input=userInput,
            text=True,
            capture_output=True,
            timeout=10
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return result.stdout

    def testExampleFile(self):
        self.assertEqual(self.runNios(LAB_FOLDER / "basicFunctions.nios"), "9\n5\n3\nnil\nnil\n")

    def testRecursionAndScopes(self):
        output = self.runNios(userInput=(
            "let x = 10;\n"
            "fx readX() { return x; }\n"
            "fx sum(x) { if (x == 0) return readX(); return sum(x - 1) + x; }\n"
            "{ let x = 3; show sum(x); show x; }\n"
            "show x;\n"
        ))
        self.assertEqual(output, "REPL mode\n16\n3\n10\n")

    def testDeclarationAndReturnErrors(self):
        output = self.runNios(userInput=(
            "return 1;\n"
            "{ fx nested() {} }\n"
            "fx duplicate(x, x) { return x; }\n"
            "fx missingBrace() show 1;\n"
        ))
        expected = (
            "REPL mode\n"
            "[line 1] Error at 'return': Can't return outside a function.\n"
            "[line 1] Error at 'fx': Functions must be declared at the top level.\n"
            "[line 1] Error at 'x': Duplicate parameter name.\n"
            "[line 1] Error at 'show': Expected '{' before function body.\n"
        )
        self.assertEqual(output, expected)

    def testCallErrorsAndScopeRestoration(self):
        output = self.runNios(userInput=(
            "let x = 9; fx fail(x) { return 1 / 0; }\n"
            "missing();\n"
            "fail();\n"
            "show fail;\n"
            "fx runFail() { return fail(3); }\n"
            "runFail();\n"
            "show x;\n"
        ))
        expected = (
            "REPL mode\n"
            "[line 1] Error at 'missing': Undefined function.\n"
            "[line 1] Error at 'fail': Expected 1 arguments but got 0.\n"
            "[line 1] Error at 'fail': Undefined variable.\n"
            "[line 1] In call to 'runFail' -> [line 1] In call to 'fail' -> "
            "[line 1] Error at '/': Division by zero.\n"
            "9\n"
        )
        self.assertEqual(output, expected)

    def testThrowSkipsFailedCallsAndContinuesFile(self):
        self.assertEqual(
            self.runNios(LAB_FOLDER / "throwTest.nios"),
            "[line 5] In call to 'reject' -> [line 2] Error at 'throw': Invalid input.\n"
            "[line 6] In call to 'reject' -> [line 2] Error at 'throw': Still invalid.\n"
            "continued\n"
        )

    def testOnlyValidThrowsContinueCurrentReplInput(self):
        output = self.runNios(userInput='throw 42; show 0;\nthrow "Rejected."; show 1;\n')
        self.assertEqual(
            output,
            "REPL mode\n"
            "[line 1] Error at 'throw': Throw message must be a string.\n"
            "[line 1] Error at 'throw': Rejected.\n"
            "1\n"
        )

    def testSyntaxErrorsPreventThrowFromRunning(self):
        output = self.runNios(userInput='throw "Not executed."; show ;\n')
        self.assertEqual(output, "REPL mode\n[line 1] Error at ';': Expected an expression.\n")

    def testOutputModes(self):
        source = "fx one() { return 1; }\nshow one();\n"
        tree = "(fx one (params) (block (return 1)))\n"
        call = "(show (call one))\n"
        cases = {
            "-s": "FX LABEL LEFT_PAREN RIGHT_PAREN LEFT_BRACE RETURN NUM SEMICOLON RIGHT_BRACE\n"
                  "SHOW LABEL LEFT_PAREN RIGHT_PAREN SEMICOLON\n",
            "-p": tree + call,
            "-a": "fx one() { return 1; }\n" + tree + "show one();\n" + call + "(show (1))\n1\n",
        }
        for flag, expected in cases.items():
            with self.subTest(flag=flag):
                self.assertEqual(self.runNios(flag, userInput=source), "REPL mode\n" + expected)
