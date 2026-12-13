import ast
import pathlib
import tempfile
import unittest

from PySide6.QtWidgets import QApplication

from core.hp48_io import (
    decode_hp48_binary,
    default_iopar,
    deserialize_hp48_file,
    encode_hp48_binary,
    kermit_build_packet,
    kermit_parse_packet,
    load_hp48_file,
    pack_transfer,
    save_hp48_file,
    serialize_hp48_file,
    unpack_transfer,
    xmodem_build_block,
    xmodem_parse_block,
)
from core.hp48_objects import HP48List, HP48Program, HP48String
from gui.hp48_adapter import HP48Adapter
from gui.hp48_io_dialog import HP48IODialog
from gui.mainwindow import MainWindow


class TestHP48IO(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_io.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    self.assertFalse(n.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("PySide6", "gui", "matplotlib")))

    def test_ascii_binary_kermit_xmodem_roundtrip(self):
        prog = HP48Program("2 3 +")
        txt = serialize_hp48_file(prog, "RAD")
        obj, mode = deserialize_hp48_file(txt)
        self.assertEqual(obj, prog)
        self.assertEqual(mode, "RAD")

        raw_bin = encode_hp48_binary(prog, "DEG")
        self.assertTrue(raw_bin.startswith(b"HPHP48-R"))
        obj_b, mode_b = decode_hp48_binary(raw_bin)
        self.assertEqual(obj_b, prog)
        self.assertEqual(mode_b, "DEG")

        pkt = kermit_build_packet(3, "D", b"HP48GX")
        seq, ptype, data = kermit_parse_packet(pkt)
        self.assertEqual((seq, ptype, data), (3, "D", b"HP48GX"))

        blk = xmodem_build_block(1, b"XMODEM_DATA", use_crc16=True)
        bnum, xdata = xmodem_parse_block(blk, use_crc16=True)
        self.assertEqual((bnum, xdata), (1, b"XMODEM_DATA"))

        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "test.hp48"
            save_hp48_file(prog, p, binary=True)
            loaded, _ = load_hp48_file(p)
            self.assertEqual(loaded, prog)

        cfg = default_iopar()
        cfg["protocol"] = "XMODEM"
        cfg["transfer_mode"] = "BIN"
        frame = pack_transfer(HP48List([1.0, 2.0]), iopar=cfg)
        res, _ = unpack_transfer(frame, iopar=cfg)
        self.assertEqual(res, HP48List([1.0, 2.0]))

    def test_adapter_io_commands_and_dialog(self):
        app = QApplication.instance() or QApplication([])
        _ = app
        mw = MainWindow(continuous_program=False)
        adp = HP48Adapter(mw)

        adp._run_cmd("IOPAR")
        self.assertIsInstance(adp.obj_stack[0], HP48List)
        adp._run_cmd("DROP")

        # SEND y RECV con KERMIT + BIN
        adp._run_cmd("KERM")
        adp._run_cmd("BIN")
        adp._push_object(HP48Program("4 5 *"), lift=True)
        adp._run_cmd("SEND")
        adp._run_cmd("RECV")
        self.assertEqual(adp.obj_stack[0], HP48Program("4 5 *"))

        # XMIT y SRECV
        adp._push_object(HP48String("HELLO"), lift=True)
        adp._run_cmd("XMIT")
        self.assertEqual(adp.obj_stack[0], 1.0)
        adp._push_object(5.0, lift=True)
        adp._run_cmd("SRECV")
        self.assertEqual(adp.obj_stack[0], 1.0)
        self.assertEqual(adp.obj_stack[1], HP48String("HELLO"))

        dlg = HP48IODialog(adp.iopar)
        self.assertEqual(dlg.get_iopar()["protocol"], "KERMIT")
        dlg.close()
        mw.close()
