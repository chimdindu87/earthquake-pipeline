import datetime as dt, pathlib, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import capture

DAY = dt.date(2026, 12, 16)
ALL = [{"ID": i, "YEAR": 1921 + i % 106, "DEATHS": i} for i in range(3000)]


def fake_noaa(url, params, tries=4):
    a, b = [int(x[-4:]) for x in params["where"].split(" AND ")]
    rows = [r for r in ALL if a <= r["YEAR"] <= b]
    if "returnCountOnly" in params:
        return {"count": len(rows)}
    return {"features": [{"attributes": r} for r in rows[:1000]], "exceededTransferLimit": len(rows) > 1000}


class Capture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = mock.patch.object(capture, "ROOT", pathlib.Path(self.tmp.name)).start()
        self.addCleanup(mock.patch.stopall)
        self.addCleanup(self.tmp.cleanup)

    def files(self, name="noaa"):
        return sorted(p.name for p in (capture.ROOT / "raw" / name).glob("*"))

    def test_gets_every_row_past_the_1000_limit(self):
        with mock.patch.object(capture, "get", fake_noaa):
            self.assertEqual(capture.noaa(DAY), ALL)

    def test_saves_only_when_something_changed(self):
        self.assertTrue(capture.save("noaa", ALL, DAY))
        self.assertFalse(capture.save("noaa", ALL, DAY + dt.timedelta(1)))
        revised = [dict(r, DEATHS=5) if r["ID"] == 9 else r for r in ALL]
        self.assertTrue(capture.save("noaa", revised, DAY + dt.timedelta(2)))
        self.assertEqual(self.files(), ["2026-12-16.json.gz", "2026-12-18.json.gz"])

    def test_refuses_a_big_drop(self):
        capture.save("noaa", ALL, DAY)
        with self.assertRaises(RuntimeError):
            capture.save("noaa", ALL[:2000], DAY + dt.timedelta(1))
        self.assertEqual(len(self.files()), 1)

    def test_one_source_failing_does_not_stop_the_other(self):
        with mock.patch.object(capture, "noaa", side_effect=RuntimeError("503")), \
                mock.patch.object(capture, "usgs", return_value=[{"id": "a"}]):
            self.assertTrue(capture.main())
        self.assertEqual(len(self.files("usgs")), 1)
        self.assertIn("failed", (capture.ROOT / "runs.csv").read_text())


if __name__ == "__main__":
    unittest.main()
