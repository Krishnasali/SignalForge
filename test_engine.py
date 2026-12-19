import unittest
from pathlib import Path

from engine import run, parse

CSV = (Path(__file__).parent / 'web/sample.csv').read_text()


class TestMonitor(unittest.TestCase):
    def test_measurement(self):
        result = run({'csv': CSV})
        self.assertEqual(result['test'], 600)
        self.assertGreater(result['metrics']['f1'], .75)
        self.assertEqual(sum(result['metrics'][k] for k in ('tp','fp','fn','tn')), 600)

    def test_no_label_leakage(self):
        stripped = '\n'.join(line.rsplit(',', 1)[0] for line in CSV.splitlines())
        a, b = run({'csv': CSV}), run({'csv': stripped})
        self.assertIsNone(b['metrics'])
        self.assertEqual([r['score'] for r in a['rows']], [r['score'] for r in b['rows']])

    def test_future_does_not_change_threshold(self):
        changed = CSV[:CSV.rindex('\n1199,')] + '\n1199,1000,23,1500,9,1'
        a, b = run({'csv': CSV}), run({'csv': changed})
        self.assertEqual(a['threshold'], b['threshold'])
        self.assertEqual(a['rows'][:-1], b['rows'][:-1])

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            parse(CSV.replace('0,', 'nan,', 1))

    def test_order(self):
        with self.assertRaisesRegex(ValueError, 'increase'):
            parse(CSV.replace('\n1,', '\n0,', 1))

    def test_quantile(self):
        with self.assertRaises(ValueError):
            run({'csv': CSV, 'quantile': 101})


if __name__ == '__main__':
    unittest.main()
