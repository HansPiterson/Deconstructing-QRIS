"""Regression checks for the independent research model."""
import unittest
from experiments import CASES, SCENARIOS, ledger_trace, parse_tlv, probability, reconcile, record_for, verify_frame


class ProtocolTests(unittest.TestCase):
    def test_structure(self):
        for name, value, valid in CASES:
            with self.subTest(name=name):
                if valid:
                    self.assertIsInstance(parse_tlv(value), dict)
                else:
                    with self.assertRaises(ValueError):
                        parse_tlv(value)

    def test_amount_presence(self):
        self.assertNotIn("92", parse_tlv("9003LAB9101S"))
        self.assertEqual(parse_tlv("9003LAB9101D9203125")["92"], "125")

    def test_template_scope(self):
        self.assertEqual(parse_tlv("9001Z94079003LAB"), {"90": "Z", "94": {"90": "LAB"}})

    def test_integrity_vector(self):
        self.assertTrue(verify_frame(b"123456789|29B1"))
        for value in (b"123456788|29B1", b"123456789|xxxx", b"12345678929B1"):
            self.assertFalse(verify_frame(value))

    def test_collision_model(self):
        self.assertEqual(probability(1), 0)
        self.assertAlmostEqual(probability(2), 1 / 65536)
        self.assertEqual(probability(65537), 1)


class LedgerTests(unittest.TestCase):
    def test_receipt_labels(self):
        for name, _, mode, label in SCENARIOS:
            with self.subTest(name=name):
                self.assertEqual(reconcile(record_for(mode)), label)

    def test_repeated_receipt_does_not_post_twice(self):
        trace = ledger_trace()
        self.assertFalse(trace[3]["applied"])
        self.assertEqual(trace[2]["provider_receivable"], trace[3]["provider_receivable"])
        self.assertFalse(trace[4]["applied"])
        self.assertEqual(trace[4]["result"], "paid")
        self.assertNotIn("merchant_net", trace[2])
        self.assertNotIn("merchant_net", trace[-2])
        self.assertEqual(trace[-1]["merchant_net"] + trace[-1]["fee"], trace[-1]["interparty_settled"])


if __name__ == "__main__":
    unittest.main()
