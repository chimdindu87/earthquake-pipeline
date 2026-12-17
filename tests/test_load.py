import gzip, json, pathlib, sys, tempfile, unittest
from unittest import mock

try:
    from google.cloud.exceptions import NotFound
except ImportError:
    raise unittest.SkipTest("google-cloud-bigquery is not installed")

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import load


class Load(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        raw = pathlib.Path(tmp.name)
        (raw / "noaa").mkdir()
        for day in ("2026-12-17", "2026-12-18"):
            (raw / "noaa" / f"{day}.json.gz").write_bytes(gzip.compress(json.dumps([{"ID": 7, "DEATHS": 3}]).encode()))
        mock.patch.object(load, "RAW", raw).start()
        self.addCleanup(mock.patch.stopall)
        self.client = mock.Mock()
        self.client.load_table_from_json.return_value.output_rows = 1

    def targets(self):
        return [c.args[1] for c in self.client.load_table_from_json.call_args_list]

    def test_first_run_loads_every_copy(self):
        self.client.get_table.side_effect = NotFound("none yet")
        load.load_source(self.client, "p.d", "noaa")
        self.assertEqual(self.targets(), ["p.d.raw_noaa$20261217", "p.d.raw_noaa$20261218"])
        self.assertEqual(self.client.load_table_from_json.call_args_list[0].args[0],
                         [{"saved_on": "2026-12-17", "id": "7", "record": {"ID": 7, "DEATHS": 3}}])

    def test_skips_days_already_loaded(self):
        self.client.query_and_wait.return_value = [mock.Mock(saved_on="2026-12-17")]
        load.load_source(self.client, "p.d", "noaa")
        self.assertEqual(self.targets(), ["p.d.raw_noaa$20261218"])

    def test_loads_the_latest_day_again(self):
        self.client.query_and_wait.return_value = [mock.Mock(saved_on=d) for d in ("2026-12-17", "2026-12-18")]
        load.load_source(self.client, "p.d", "noaa")
        self.assertEqual(self.targets(), ["p.d.raw_noaa$20261218"])

    def test_stops_if_rows_go_missing(self):
        self.client.get_table.side_effect = NotFound("none yet")
        self.client.load_table_from_json.return_value.output_rows = 0
        with self.assertRaises(RuntimeError):
            load.load_source(self.client, "p.d", "noaa")


if __name__ == "__main__":
    unittest.main()
