"""El parser distingue BIAN de OFB por la carpeta y el prefijo del archivo."""
import unittest

from ofb_bian.paths import DATA
from ofb_bian.procesar_openapi import discover


class DiscoverTests(unittest.TestCase):
    def test_catalogo_completo(self):
        items = discover(DATA)
        kinds = {kind for _path, kind, _url in items}
        self.assertIn("BIAN", kinds)
        self.assertIn("BANCO", kinds)
        self.assertEqual(len(items), 296)
        self.assertEqual(sum(1 for _p, kind, _u in items if kind == "BIAN"), 258)
        self.assertEqual(sum(1 for _p, kind, _u in items if kind == "BANCO"), 38)


if __name__ == "__main__":
    unittest.main()
