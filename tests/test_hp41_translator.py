"""
tests/test_hp41_translator.py — Tests del traductor HP-41C (Fase 18)
=====================================================================

Cubre to_hp41 / from_hp41. Sin PySide6.

Ejecutar:
    python -m unittest tests.test_hp41_translator -v
"""

import unittest

from core.program import Instruction, Op, Program
from core.hp41_translator import to_hp41, from_hp41

class TestHp41Translator(unittest.TestCase):

    def test_to_hp41_basico(self):
        """to_hp41 convierte LBL/PUSH/RPN/END a texto HP-41C."""
        p = Program()
        p.append(Instruction(Op.LBL, "01"))
        p.append(Instruction(Op.PUSH, "2"))
        p.append(Instruction(Op.PUSH, "3"))
        p.append(Instruction(Op.RPN, "+"))
        p.append(Instruction(Op.END))
        self.assertEqual(to_hp41(p), "LBL 01\n2\n3\n+\nEND")

    def test_from_hp41_basico(self):
        """from_hp41 parsea LBL/PUSH/RPN/END."""
        text = "LBL 01\n2\n3\n+\nEND"
        p = from_hp41(text)
        self.assertEqual(p.size, 5)
        self.assertEqual(p.instruction_at(0).op, Op.LBL)
        self.assertEqual(p.instruction_at(0).arg, "01")
        self.assertEqual(p.instruction_at(1).op, Op.PUSH)
        self.assertEqual(p.instruction_at(3).op, Op.RPN)

    def test_roundtrip(self):
        """to_hp41 → from_hp41 preserva instrucciones."""
        p = Program()
        p.append(Instruction(Op.LBL, "HEX"))
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.ASTO, "10"))
        p.append(Instruction(Op.PROMPT))
        p.append(Instruction(Op.END))
        p2 = from_hp41(to_hp41(p))
        self.assertEqual(p2.size, 5)
        self.assertEqual(p2.instruction_at(0).op, Op.LBL)
        self.assertEqual(p2.instruction_at(1).op, Op.ALPHA)
        self.assertEqual(p2.instruction_at(2).op, Op.ASTO)

    def test_from_hp41_roll(self):
        """from_hp41 parsea RDN, RUP, X<>Y."""
        p = from_hp41("RDN\nRUP\nX<>Y")
        self.assertEqual(p.size, 3)
        self.assertEqual(p.instruction_at(0).op, Op.ROLL)
        self.assertEqual(p.instruction_at(0).arg, "RDN")

    def test_from_hp41_flags(self):
        """from_hp41 parsea SF, CF, FS?, FC?."""
        p = from_hp41("SF 10\nCF 10\nFS? 10\nFC? 10")
        self.assertEqual(p.size, 4)
        self.assertEqual(p.instruction_at(0).op, Op.FLAG)
        self.assertEqual(p.instruction_at(0).arg, "SF:10")
        self.assertEqual(p.instruction_at(2).arg, "FS?:10")

    def test_from_hp41_registros(self):
        """from_hp41 parsea STO, RCL, ST+, RCL IND."""
        p = from_hp41("STO 10\nRCL 10\nST+ 10\nRCL IND 10")
        self.assertEqual(p.size, 4)
        self.assertEqual(p.instruction_at(0).op, Op.STO)
        self.assertEqual(p.instruction_at(2).op, Op.STO_ADD)
        self.assertEqual(p.instruction_at(3).op, Op.RCL_IND)

    def test_from_hp41_alpha(self):
        """from_hp41 parsea ALPHA y ALPHA_APPEND."""
        p = from_hp41('"INPUT?"\n>A')
        self.assertEqual(p.size, 2)
        self.assertEqual(p.instruction_at(0).op, Op.ALPHA)
        self.assertEqual(p.instruction_at(0).arg, "INPUT?")
        self.assertEqual(p.instruction_at(1).op, Op.ALPHA_APPEND)
        self.assertEqual(p.instruction_at(1).arg, "A")

    def test_from_hp41_unknown(self):
        """from_hp41 lanza ValueError con instrucción desconocida."""
        with self.assertRaises(ValueError):
            from_hp41("FOOBARBAZ")

    def test_from_hp41_lastx(self):
        """from_hp41 parsea LASTX como Op.LASTX (no XEQ 'LASTX')."""
        p = from_hp41("LASTX")
        self.assertEqual(p.instruction_at(0).op, Op.LASTX)
        self.assertIsNone(p.instruction_at(0).arg)

    def test_to_hp41_lastx(self):
        """to_hp41 convierte Op.LASTX a 'LASTX'."""
        p = Program()
        p.append(Instruction(Op.LASTX))
        text = to_hp41(p)
        self.assertEqual(text, "LASTX")

    def test_to_hp41_binary_pow(self):
        """to_hp41 convierte Op.BINARY 'pow' a 'Y^X' (tecla dedicada)."""
        p = Program()
        p.append(Instruction(Op.BINARY, "pow"))
        self.assertEqual(to_hp41(p), "Y^X")

    def test_to_hp41_binary_mod(self):
        """to_hp41 convierte Op.BINARY 'mod' a 'MOD' (tecla dedicada)."""
        p = Program()
        p.append(Instruction(Op.BINARY, "mod"))
        self.assertEqual(to_hp41(p), "MOD")

    def test_roundtrip_binary_pow(self):
        """Y^X → from_hp41 → to_hp41 → 'Y^X' (preserva)."""
        p = from_hp41("Y^X")
        self.assertEqual(p.instruction_at(0).op, Op.BINARY)
        self.assertEqual(p.instruction_at(0).arg, "pow")
        self.assertEqual(to_hp41(p), "Y^X")

    def test_roundtrip_binary_mod(self):
        """MOD → from_hp41 → to_hp41 → 'MOD' (preserva)."""
        p = from_hp41("MOD")
        self.assertEqual(p.instruction_at(0).op, Op.BINARY)
        self.assertEqual(p.instruction_at(0).arg, "mod")
        self.assertEqual(to_hp41(p), "MOD")

    def test_from_hp41_modulo_dsz(self):
        """from_hp41 parsea '7DSZ' como Op.XEQ (módulo externo, no falla)."""
        p = from_hp41("7DSZ")
        self.assertEqual(p.size, 1)
        self.assertEqual(p.instruction_at(0).op, Op.XEQ)
        self.assertEqual(p.instruction_at(0).arg, "7DSZ")

    def test_to_hp41_modulo_dsz(self):
        """to_hp41 emite '7DSZ' (sin 'XEQ ') para módulos externos."""
        p = Program()
        p.append(Instruction(Op.XEQ, "7DSZ"))
        self.assertEqual(to_hp41(p), "7DSZ")

    def test_from_hp41_st_ind_nn(self):
        """from_hp41 parsea 'ST- IND 25' como Op.STO_SUB_IND '25'."""
        p = from_hp41("ST- IND 25")
        self.assertEqual(p.instruction_at(0).op, Op.STO_SUB_IND)
        self.assertEqual(p.instruction_at(0).arg, "25")

    def test_to_hp41_st_ind_nn(self):
        """to_hp41 emite 'ST- IND 25' desde Op.STO_SUB_IND '25'."""
        p = Program()
        p.append(Instruction(Op.STO_SUB_IND, "25"))
        self.assertEqual(to_hp41(p), "ST- IND 25")

    def test_from_hp41_sci_con_plus(self):
        """from_hp41 parsea '1 E+2' como Op.E2 (exponente con '+' explícito)."""
        p = from_hp41("1 E+2")
        self.assertEqual(p.size, 1)
        self.assertEqual(p.instruction_at(0).op, Op.E2)

    def test_from_hp41_sci_con_plus_no_e2(self):
        """from_hp41 parsea '2.5 E+3' como Op.PUSH '2500.0'."""
        p = from_hp41("2.5 E+3")
        self.assertEqual(p.size, 1)
        self.assertEqual(p.instruction_at(0).op, Op.PUSH)
        self.assertEqual(p.instruction_at(0).arg, "2500.0")

    # ------------------------------------------------------------------
    # v1.5.0: 11 funciones HP-41C nativas vía from_hp41
    # ------------------------------------------------------------------

    def test_from_hp41_aview(self):
        p = from_hp41("AVIEW")
        self.assertEqual(p.instruction_at(0).op, Op.AVIEW)
        self.assertIsNone(p.instruction_at(0).arg)

    def test_from_hp41_clrg(self):
        p = from_hp41("CLRG")
        self.assertEqual(p.instruction_at(0).op, Op.CLRG)

    def test_from_hp41_clst(self):
        p = from_hp41("CLST")
        self.assertEqual(p.instruction_at(0).op, Op.CLST)

    def test_from_hp41_deg(self):
        p = from_hp41("DEG")
        self.assertEqual(p.instruction_at(0).op, Op.DEG)

    def test_from_hp41_rad(self):
        p = from_hp41("RAD")
        self.assertEqual(p.instruction_at(0).op, Op.RAD)

    def test_from_hp41_grad(self):
        p = from_hp41("GRAD")
        self.assertEqual(p.instruction_at(0).op, Op.GRAD)

    def test_from_hp41_p_r(self):
        p = from_hp41("P-R")
        self.assertEqual(p.instruction_at(0).op, Op.P_R)

    def test_from_hp41_r_p(self):
        p = from_hp41("R-P")
        self.assertEqual(p.instruction_at(0).op, Op.R_P)

    def test_from_hp41_d_r(self):
        p = from_hp41("D-R")
        self.assertEqual(p.instruction_at(0).op, Op.D_R)

    def test_from_hp41_percent(self):
        p = from_hp41("%")
        self.assertEqual(p.instruction_at(0).op, Op.PERCENT)

    def test_from_hp41_percent_ch(self):
        p = from_hp41("%CH")
        self.assertEqual(p.instruction_at(0).op, Op.PERCENT_CH)

    def test_roundtrip_nativas(self):
        """to_hp41 → from_hp41 devuelve la misma Op para las 11 nativas."""
        nativas = [
            Op.AVIEW, Op.CLRG, Op.CLST, Op.DEG, Op.RAD, Op.GRAD,
            Op.P_R, Op.R_P, Op.D_R, Op.PERCENT, Op.PERCENT_CH,
        ]
        for op in nativas:
            p = Program()
            p.append(Instruction(op))
            p2 = from_hp41(to_hp41(p))
            self.assertEqual(p2.instruction_at(0).op, op,
                             f"round-trip roto para {op.name}")


if __name__ == "__main__":
    unittest.main()
