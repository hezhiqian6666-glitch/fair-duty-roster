import unittest
from datetime import date

from fair_duty_roster.exporters import to_csv, to_ics, to_markdown
from fair_duty_roster.roster import RosterConfig, build_roster, pick_quota_dates, summarize


def make_config(**overrides):
    base = dict(
        staff=["Alice", "Bob", "Carol"],
        start=date(2027, 1, 1),
        end=date(2027, 12, 31),
        monthly_quota=4,
    )
    base.update(overrides)
    return RosterConfig(**base)


class RotationTests(unittest.TestCase):
    def test_rotation_is_continuous_across_months(self):
        config = make_config(
            cover_dates=[date(2027, 1, 30), date(2027, 1, 31), date(2027, 2, 6), date(2027, 2, 7)],
            monthly_quota=0,
        )
        people = [a.person for a in build_roster(config)]
        self.assertEqual(people, ["Alice", "Bob", "Carol", "Alice"])

    def test_special_duty_does_not_consume_a_turn(self):
        config = make_config(
            cover_dates=[date(2027, 2, 6), date(2027, 2, 13)],
            monthly_quota=0,
            special_duty={date(2027, 2, 7): "Dave", date(2027, 2, 8): "Dave"},
        )
        roster = build_roster(config)
        self.assertEqual(
            [(a.day.isoformat(), a.person, a.kind) for a in roster],
            [
                ("2027-02-06", "Alice", "rotation"),
                ("2027-02-07", "Dave", "special"),
                ("2027-02-08", "Dave", "special"),
                ("2027-02-13", "Bob", "rotation"),
            ],
        )

    def test_unavailable_person_keeps_place_in_line(self):
        config = make_config(
            cover_dates=[date(2027, 3, 6), date(2027, 3, 7), date(2027, 3, 13)],
            monthly_quota=0,
            unavailable={"Alice": {date(2027, 3, 6)}},
        )
        people = [a.person for a in build_roster(config)]
        # Bob covers first; Alice is next in line, not skipped for good.
        self.assertEqual(people, ["Bob", "Carol", "Alice"])

    def test_nobody_available_raises(self):
        config = make_config(
            cover_dates=[date(2027, 3, 6)],
            monthly_quota=0,
            unavailable={name: {date(2027, 3, 6)} for name in ["Alice", "Bob", "Carol"]},
        )
        with self.assertRaises(ValueError):
            build_roster(config)

    def test_full_year_counts_differ_by_at_most_one(self):
        config = make_config(staff=["A", "B", "C", "D", "E"])
        summary = summarize(build_roster(config), config.staff)
        totals = [counts["total"] for counts in summary.values()]
        self.assertEqual(sum(totals), 48)
        self.assertLessEqual(max(totals) - min(totals), 1)


class QuotaDateTests(unittest.TestCase):
    def test_quota_picks_weekends_first(self):
        config = make_config(start=date(2027, 1, 1), end=date(2027, 1, 31))
        picked = pick_quota_dates(config)
        self.assertEqual(len(picked), 4)
        self.assertTrue(all(d.weekday() >= 5 for d in picked))

    def test_special_days_do_not_use_quota_slots(self):
        config = make_config(
            start=date(2027, 2, 1),
            end=date(2027, 2, 28),
            special_duty={date(2027, 2, 6): "Dave", date(2027, 2, 7): "Dave"},
        )
        picked = pick_quota_dates(config)
        self.assertEqual(len(picked), 4)
        self.assertNotIn(date(2027, 2, 6), picked)


class ExporterTests(unittest.TestCase):
    def setUp(self):
        config = make_config(cover_dates=[date(2027, 1, 2)], monthly_quota=0)
        self.roster = build_roster(config)

    def test_csv(self):
        self.assertIn("2027-01-02,Sat,Alice,rotation,", to_csv(self.roster))

    def test_markdown(self):
        self.assertIn("| 2027-01-02 | Sat | Alice | rotation |", to_markdown(self.roster))

    def test_ics(self):
        ics = to_ics(self.roster)
        self.assertIn("DTSTART;VALUE=DATE:20270102", ics)
        self.assertIn("SUMMARY:Duty: Alice", ics)


if __name__ == "__main__":
    unittest.main()
