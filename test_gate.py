import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import pipeline as p


class Gate(unittest.TestCase):
    def test_release(self):
        with TemporaryDirectory() as tmp, patch.object(p,'ROOT',Path(tmp)):
            d = Path(tmp)
            p.prepare(d)
            p.evaluate(d,'baseline')
            with self.assertRaises(SystemExit):
                p.validate(d)
            with self.assertRaises(SystemExit):
                p.publish(d)
            self.assertFalse((d/'releases').exists())
            p.evaluate(d,'stable')
            p.validate(d)
            p.publish(d)
            p.save(d/'model.json',{})
            with self.assertRaises(SystemExit):
                p.publish(d)
