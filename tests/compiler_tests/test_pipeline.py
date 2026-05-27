import unittest

from backend.compiler.compiler_driver import compile_code


class CompilerPipelineTests(unittest.TestCase):
    def test_end_to_end_program(self):
        code = """
        var x = 10;
        var y = 20;

        if (x < y) {
            print(x + y);
        } else {
            print(0);
        }

        var i = 0;
        while (i < 3) {
            print(i);
            i = i + 1;
        }

        for (var j = 0; j < 2; j = j + 1) {
            print(j);
        }
        """
        res = compile_code(code, debug=True, run=True)
        self.assertEqual(res["output"], ["30", "0", "1", "2", "0", "1"])

    def test_semantic_undefined_variable(self):
        code = """
        print(x);
        """
        with self.assertRaises(Exception) as ctx:
            compile_code(code, run=False)
        self.assertIn("Undefined variable 'x'", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()

