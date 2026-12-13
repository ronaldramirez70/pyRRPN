import unittest

from core.hp48_lists import (
    list_add,
    list_delta,
    list_geti,
    list_pos,
    list_prod,
    list_puti,
    list_rev,
    list_scale_op,
    list_seq,
    list_sort,
    list_sub,
    list_sum,
)
from core.hp48_objects import HP48Algebraic, HP48Complex, HP48List, HP48String


class TestHP48Lists(unittest.TestCase):
    def test_sort_rev_pos_sub(self):
        self.assertEqual(list_sort([3.0, 1.0, 4.0, 2.0]), [1.0, 2.0, 3.0, 4.0])
        self.assertEqual(list_rev([1.0, 2.0, 3.0]), [3.0, 2.0, 1.0])
        self.assertEqual(list_pos([10.0, 20.0, 30.0], 20.0), 2.0)
        self.assertEqual(list_pos([10.0, 20.0, 30.0], 99.0), 0.0)
        self.assertEqual(list_sub([10.0, 20.0, 30.0, 40.0], 2, 3), [20.0, 30.0])
        self.assertEqual(list_sub("HP48GX", 3, 4), "48")

    def test_sum_prod_delta_add_scale(self):
        self.assertEqual(list_sum([1.0, 2.0, 3.0, 4.0]), 10.0)
        self.assertEqual(list_sum([HP48String("HP"), HP48String("48")]), HP48String("HP48"))
        self.assertEqual(list_prod([2.0, 3.0, 4.0]), 24.0)
        self.assertEqual(list_delta([1.0, 4.0, 9.0, 16.0]), [3.0, 5.0, 7.0])
        self.assertEqual(list_add(HP48List([1.0, 2.0]), HP48List([3.0, 4.0])), [4.0, 6.0])
        self.assertEqual(list_scale_op(HP48List([2.0, 4.0]), 2.0, "*"), [4.0, 8.0])
        self.assertEqual(list_sum([HP48Complex(1.0, 2.0), HP48Complex(3.0, -1.0)]), HP48Complex(4.0, 1.0))

    def test_geti_puti_and_seq(self):
        val, nxt = list_geti([10.0, 20.0], 1)
        self.assertEqual((val, nxt), (10.0, 2.0))
        val2, nxt2 = list_geti([10.0, 20.0], 2)
        self.assertEqual((val2, nxt2), (20.0, 1.0))

        new_l, nxt_p = list_puti([10.0, 20.0], 2, 99.0)
        self.assertEqual((new_l, nxt_p), ([10.0, 99.0], 1.0))

        self.assertEqual(list_seq(HP48Algebraic("X^2"), "X", 1.0, 4.0, 1.0), [1.0, 4.0, 9.0, 16.0])
        self.assertEqual(list_seq(HP48Algebraic("X"), "X", 3.0, 1.0, -1.0), [3.0, 2.0, 1.0])


if __name__ == "__main__":
    unittest.main()
