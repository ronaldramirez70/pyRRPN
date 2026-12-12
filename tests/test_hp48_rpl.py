import ast
import pathlib
import unittest

from core.hp48_rpl import execute_rpl


def _make_exec(stack):
    def exec_cmd(tok):
        up = tok.upper()
        if up == "DUP":
            stack.insert(0, stack[0])
        elif up == "SWAP":
            stack[0], stack[1] = stack[1], stack[0]
        elif up == "DROP":
            stack.pop(0)
        elif up == "OVER":
            stack.insert(0, stack[1])
        elif up == "+":
            b = stack.pop(0)
            a = stack.pop(0)
            stack.insert(0, a + b)
        elif up == "-":
            b = stack.pop(0)
            a = stack.pop(0)
            stack.insert(0, a - b)
        elif up == "*":
            b = stack.pop(0)
            a = stack.pop(0)
            stack.insert(0, a * b)
        elif up == "/":
            b = stack.pop(0)
            a = stack.pop(0)
            stack.insert(0, a / b)
        else:
            raise ValueError(f"Comando desconocido: {tok}")
    return exec_cmd


class TestHP48RPL(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_rpl.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    self.assertFalse(n.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("PySide6", "gui", "matplotlib")))

    def test_if_then_else_end(self):
        st2 = [5.0]
        execute_rpl("IF DUP 3 > THEN 10 + ELSE 10 - END", st2, _make_exec(st2))
        self.assertEqual(st2[0], 15.0)
        st3 = [2.0]
        execute_rpl("IF DUP 3 > THEN 10 + ELSE 10 - END", st3, _make_exec(st3))
        self.assertEqual(st3[0], -8.0)

    def test_for_next_and_step(self):
        st = []
        execute_rpl("0 1 5 FOR i i + NEXT", st, _make_exec(st))
        self.assertEqual(st[0], 15.0)

        st2 = []
        execute_rpl("0 2 6 FOR k k + 2 STEP", st2, _make_exec(st2))
        self.assertEqual(st2[0], 12.0)

    def test_while_repeat_and_do_until(self):
        st = [1.0]
        execute_rpl("WHILE DUP 8 < REPEAT 2 * END", st, _make_exec(st))
        self.assertEqual(st[0], 8.0)

        st2 = [1.0]
        execute_rpl("DO 1 + UNTIL DUP 4 >= END", st2, _make_exec(st2))
        self.assertEqual(st2[0], 4.0)

    def test_local_variables_arrow(self):
        st = [3.0, 4.0]
        execute_rpl("\u2192 a b \u00ab a a * b b * + \u00bb", st, _make_exec(st))
        self.assertEqual(st[0], 25.0)

    def test_iferr_and_max_steps(self):
        st = [0.0, 1.0]
        execute_rpl("IFERR / THEN -1 END", st, _make_exec(st))
        self.assertEqual(st[0], -1.0)

        with self.assertRaises(RuntimeError):
            inf_st = []
            execute_rpl("WHILE 1 REPEAT 1 DROP END", inf_st, _make_exec(inf_st), max_steps=50)



    def test_case_ift_ifte_and_nested_eval(self):
        prog_case = (
            "CASE "
            "DUP 1 == THEN DROP 100 END "
            "DUP 2 == THEN DROP 200 END "
            "DROP 999 END"
        )
        for inp, exp in [(1.0, 100.0), (2.0, 200.0), (7.0, 999.0)]:
            st = [inp]
            execute_rpl(prog_case, st, _make_exec(st))
            self.assertEqual(st[0], exp)

        st_ift = []
        execute_rpl("1 \u00ab 42 \u00bb IFT", st_ift, _make_exec(st_ift))
        self.assertEqual(st_ift[0], 42.0)

        st_ifte = []
        execute_rpl("0 \u00ab 10 \u00bb \u00ab 99 \u00bb IFTE", st_ifte, _make_exec(st_ifte))
        self.assertEqual(st_ifte[0], 99.0)

        st_ev = [5.0]
        execute_rpl("\u2192 x \u00ab \u00ab x 2 * \u00bb EVAL \u00bb", st_ev, _make_exec(st_ev))
        self.assertEqual(st_ev[0], 10.0)

if __name__ == "__main__":
    unittest.main()
