# --- start AI code --
import subprocess
import sys
import unittest
from pathlib import Path


LAB_FOLDER = Path(__file__).resolve().parents[1]
NIOS_FILE = LAB_FOLDER.parents[1] / "src" / "nios.py"


class ControlFlowTestCase(unittest.TestCase):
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

    def testExampleFiles(self):
        cases = {
            "basicIf": "x > y\n",
            "basicWhile": "0\n1\n2\n",
            "basicFor": "0\n1\n2\n3\n4\n5\n",
            "basicLogical": "true\nyippe\n"
        }
        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(self.runNios(LAB_FOLDER / (name + ".nios")), expected)

    def testElseUsesNearestIf(self):
        output = self.runNios(userInput=(
            "if (true) if (false) show 1; else show 2;\n"
            "if (true) { if (false) show 1; } else show 2;\n"
        ))
        self.assertEqual(output, "REPL mode\n2\n")

    def testDeclarationInIfBody(self):
        output = self.runNios(userInput=(
            "if (false) let n = 3;\n"
            "if (true) { let n = 3; show n; }\n"
            "show n;\n"
        ))
        self.assertEqual(output, "REPL mode\n"
                         "[line 1] Error at 'let': Use braces around a declaration in a statement body.\n"
                         "3\n[line 1] Error at 'n': Undefined variable.\n")

    def testForDesugaring(self):
        output = self.runNios("-p", userInput="for (let i = 1; i; i = 0) show i;\nfor (;;) show 1;\n")
        self.assertEqual(output, "REPL mode\n"
                         "(block (let i 1) (while i (block (show i) (expr (= i 0)))))\n"
                         "(while true (show 1))\n")

    def testZeroIterations(self):
        output = self.runNios(userInput=(
            "let n = 0; while (nil) n = 1;\n"
            "for (n = 2; false; n = 3) show missing;\n"
            "show n;\n"
        ))
        self.assertEqual(output, "REPL mode\n2\n")

    def testMissingParentheses(self):
        output = self.runNios(userInput=(
            "if (true show 1;\nwhile false) show 2;\n"
            "for ) show 3;\nfor (; false; 1 show 4;\n"
        ))
        self.assertEqual(output, "REPL mode\n"
                         "[line 1] Error at 'show': Expected ')' after if condition.\n"
                         "[line 1] Error at 'false': Expected '(' after 'while'.\n"
                         "[line 1] Error at ')': Expected '(' after 'for'.\n"
                         "[line 1] Error at 'show': Expected ')' after for clauses.\n")

    def testLogicalShortCircuit(self):
        output = self.runNios(userInput=(
            "let n = 0; show 1 or true and (n = 2);\n"
            "show nil and (n = 3); show n;\n"
            "show false or (n = 4); show n;\n"
        ))
        self.assertEqual(output, "REPL mode\n1\nnil\n0\n4\n4\n")


if __name__ == "__main__":
    unittest.main()

# --- end AI code ---
