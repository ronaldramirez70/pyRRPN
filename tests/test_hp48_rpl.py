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

    def test_aur_errors_types_same_str_and_algebraic_local(self):
        from core.hp48_objects import HP48List, HP48Program, HP48String
        from core.hp48_rpl import RPLKillError

        # -> x 'expr'
        st = [4.0]
        execute_rpl("\u2192 x 'x^2 + 3'", st, _make_exec(st))
        self.assertEqual(st[0], 19.0)

        # IFERR + DOERR + ERRN + ERRM + ERR0
        st_err = []
        execute_rpl('IFERR "Fallo" DOERR THEN ERRM ERRN END', st_err, _make_exec(st_err))
        self.assertEqual(st_err[0], 1.0)
        self.assertIsInstance(st_err[1], HP48String)
        self.assertEqual(st_err[1].text, "Fallo")

        st_err0 = []
        execute_rpl("IFERR 42 DOERR THEN ERR0 ERRN END", st_err0, _make_exec(st_err0))
        self.assertEqual(st_err0[0], 0.0)

        # KILL no es capturado por IFERR
        with self.assertRaises(RPLKillError):
            st_k = []
            execute_rpl("IFERR KILL THEN 99 END", st_k, _make_exec(st_k))

        # TYPE, SAME, ->STR, STR->
        st_t = []
        execute_rpl("5 TYPE", st_t, _make_exec(st_t))
        self.assertEqual(st_t[0], 0.0)
        execute_rpl('DROP "hola" TYPE', st_t, _make_exec(st_t))
        self.assertEqual(st_t[0], 2.0)
        execute_rpl("DROP { 1 2 } TYPE", st_t, _make_exec(st_t))
        self.assertEqual(st_t[0], 5.0)
        execute_rpl("DROP \u00ab 1 \u00bb TYPE", st_t, _make_exec(st_t))
        self.assertEqual(st_t[0], 8.0)

        st_s = []
        execute_rpl('1 1 SAME 1 "1" SAME', st_s, _make_exec(st_s))
        self.assertEqual(st_s[0], 0.0)
        self.assertEqual(st_s[1], 1.0)

        st_str = []
        execute_rpl("123 \u2192STR STR\u2192", st_str, _make_exec(st_str))
        self.assertEqual(st_str[0], 123.0)


if __name__ == "__main__":
    unittest.main()
