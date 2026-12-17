import datetime as dt
import unittest

try:
    import export_app
except ImportError:  # google-cloud-bigquery isn't installed
    export_app = None

ROW = dict(year=2010, month=1, day=12, hour=21, minute=53, magnitude=7.0, depth_km=13.0, latitude=18.457,
           longitude=-72.533, country="Haiti", region_code=90, shaking_intensity=10, deaths=316000, deaths_size_code=4,
           injuries=300000, damage_usd_millions=8000.04, damage_size_code=4, homes_destroyed=97294, caused_tsunami=True,
           place="Haiti: Port-Au-Prince", noaa_copy_from=dt.date(2026, 12, 17))
BLANK = {**ROW, "country": "Chile", "month": None, "day": None, "hour": None, "minute": None, "magnitude": None,
         "deaths": None, "damage_usd_millions": None, "caused_tsunami": False, "year": 1922}


@unittest.skipUnless(export_app, "needs google-cloud-bigquery")
class Export(unittest.TestCase):
    def test_a_row_is_packed_the_way_the_app_reads_it(self):
        packed = export_app.pack([ROW])
        self.assertEqual(packed, {"c": ["Haiti"], "e": [[2010, 1, 12, 21, 53, 7, 13, 18.46, -72.53, 0, 90, 10, 316000, 4,
                                                         300000, 8000, 4, 97294, 1, "Haiti: Port-Au-Prince"]]})

    def test_blanks_become_zero(self):
        quake = export_app.pack([BLANK])["e"][0]
        self.assertEqual([quake[i] for i in (1, 2, 3, 4, 5, 12, 15, 18)], [0] * 8)

    def test_it_refuses_a_sudden_drop(self):
        quakes, old = export_app.pack([ROW]), export_app.pack([ROW] * 10)
        with self.assertRaises(RuntimeError):
            export_app.check(quakes, {"deaths": 316000}, old)

    def test_it_refuses_totals_that_do_not_add_up(self):
        with self.assertRaises(RuntimeError):
            export_app.check(export_app.pack([ROW]), {"deaths": 1}, None)


if __name__ == "__main__":
    unittest.main()
