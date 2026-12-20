from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from lab.data import cache

class TestOutage(TestCase):
    def test_http_success_with_outage_markup(self):
        with TemporaryDirectory() as folder, patch('urllib.request.urlopen') as http:
            http.return_value.__enter__.return_value.read.return_value=b'  <!DOCTYPE html><title>Unavailable</title>'
            with self.assertRaises(ValueError):
                cache('https://example.invalid/test',folder)
            self.assertEqual(list(Path(folder).iterdir()),[])
