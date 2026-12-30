"""Deterministic checks for the campus service queue."""

import unittest

from examples.campus_service_queue.model import CampusServiceQueue


class TestCampusServiceQueue(unittest.TestCase):
    def test_immediate_service_does_not_consume_patience(self):
        model = CampusServiceQueue(n_students=1, initial_patience=1, service_time=4)
        model.run_until(2)
        self.assertEqual(model.in_service.patience.value, 1)
        self.assertEqual(model.abandoned, 0)
        model.run_until(5)
        self.assertEqual(model.served, 1)
        self.assertEqual(len(model.agents), 0)

    def test_abandonment_at_exact_continuous_time(self):
        model = CampusServiceQueue(
            n_students=2, arrival_interval=0.5, service_time=10, initial_patience=2
        )
        model.run_until(2.49)
        self.assertEqual(len(model.waiting), 1)
        self.assertEqual(model.abandoned, 0)
        model.run_until(2.5)
        self.assertEqual(model.abandoned, 1)
        self.assertEqual(model.departures[0][2], 2.5)

    def test_students_further_back_can_abandon_earlier(self):
        model = CampusServiceQueue(
            n_students=3,
            arrival_interval=1,
            service_time=10,
            initial_patience=4,
            impatience=0.5,
        )
        # At t=5 the second student runs out of patience. The third had been
        # losing 1.5 per minute from t=2, so has already left at t=14/3.
        model.run_until(4.5)
        self.assertEqual(len(model.waiting), 2)
        model.run_until(4.7)
        self.assertEqual(model.departures[0][0], 3)
        self.assertAlmostEqual(model.departures[0][2], 14 / 3)

    def test_advancing_queue_slows_patience_loss(self):
        model = CampusServiceQueue(
            n_students=3,
            arrival_interval=1,
            service_time=3,
            initial_patience=4,
            impatience=1,
        )
        model.run_until(2.5)
        student = model.waiting[-1]
        self.assertEqual(student.patience.rate, -2)
        self.assertAlmostEqual(student.patience.value, 3)
        model.run_until(3)
        self.assertEqual(student.patience.rate, -1)
        self.assertAlmostEqual(student.patience.value, 2)
        model.run_until(4.9)
        self.assertEqual(model.abandoned, 0)
        model.run_until(5)
        self.assertEqual(model.abandoned, 1)
        self.assertEqual(model.departures[-1][2], 5)

    def test_abandonment_ahead_reschedules_remaining_student(self):
        model = CampusServiceQueue(
            n_students=3,
            arrival_interval=2,
            service_time=10,
            initial_patience=4,
            impatience=0.5,
        )
        model.run_until(6)
        self.assertEqual(model.abandoned, 1)
        student = model.waiting[0]
        self.assertEqual(student.patience.rate, -1)
        self.assertAlmostEqual(student.patience.value, 1)
        model.run_until(6.9)
        self.assertEqual(model.abandoned, 1)
        model.run_until(7)
        self.assertEqual(model.abandoned, 2)
        self.assertEqual(model.departures[-1][2], 7)

    def test_service_wins_at_exact_patience_deadline(self):
        model = CampusServiceQueue(
            n_students=2, arrival_interval=1, service_time=3, initial_patience=2
        )
        model.run_until(3)
        self.assertEqual(model.in_service.unique_id, 2)
        self.assertEqual(model.abandoned, 0)
        model.run_until(6)
        self.assertEqual(model.served, 2)

    def test_conservation_and_split_runs(self):
        a = CampusServiceQueue()
        b = CampusServiceQueue()
        a.run_until(150)
        for time in (2.3, 18.2, 57.5, 150):
            b.run_until(time)
            self.assertEqual(
                b.arrived,
                b.served + b.abandoned + len(b.waiting) + int(b.in_service is not None),
            )
        self.assertEqual(a.departures, b.departures)
        self.assertEqual(a.history, b.history)
        self.assertEqual(a.arrived, a.n_students)
        self.assertEqual(a.served + a.abandoned, a.n_students)
        self.assertEqual(len(a.agents), 0)

    def test_zero_impatience_keeps_waiting_rate_constant(self):
        model = CampusServiceQueue(
            n_students=3, impatience=0, arrival_interval=1, service_time=10
        )
        model.run_until(2)
        self.assertTrue(all(s.patience.rate == -1 for s in model.waiting))


if __name__ == "__main__":
    unittest.main()
