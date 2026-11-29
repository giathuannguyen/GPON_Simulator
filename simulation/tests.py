
from django.test import TestCase
from django.core.management import call_command

from devices.models import ONT, OLT
from topology.models import FiberSegment

from simulation.services import calculate_optical_budget
from simulation.fault_services import (
    simulate_fault,
    FaultSimulationError,
)


class GPONSimulationTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        call_command("seed_demo")

        cls.ont = ONT.objects.get(
            code="ONT-001"
        )

        cls.feeder = FiberSegment.objects.get(
            code="FEEDER-PT-01"
        )

        cls.drop = FiberSegment.objects.get(
            code="DROP-001"
        )

        cls.olt = OLT.objects.get(
            code="OLT-PT-01"
        )

    # =====================================
    # KIỂM THỬ SUY HAO QUANG
    # =====================================

    def get_optical_result(self):

        return calculate_optical_budget(
            self.ont.id,
            margin=3.0,
            budget_min=13.0,
            budget_max=28.0
        )

    def test_01_distance(self):

        result = self.get_optical_result()

        self.assertAlmostEqual(
            float(result["distance"]),
            8.0,
            places=2
        )

    def test_02_downstream_loss(self):

        result = self.get_optical_result()

        self.assertAlmostEqual(
            float(result["physical_down"]),
            14.3,
            places=2
        )

    def test_03_upstream_loss(self):

        result = self.get_optical_result()

        self.assertAlmostEqual(
            float(result["physical_up"]),
            15.1,
            places=2
        )

    def test_04_design_downstream(self):

        result = self.get_optical_result()

        self.assertAlmostEqual(
            float(result["design_down"]),
            17.3,
            places=2
        )

    def test_05_design_upstream(self):

        result = self.get_optical_result()

        self.assertAlmostEqual(
            float(result["design_up"]),
            18.1,
            places=2
        )

    def test_06_optical_budget_passed(self):

        result = self.get_optical_result()

        self.assertTrue(result["passed"])

        self.assertTrue(result["path_active"])

    # =====================================
    # KIỂM THỬ THUẬT TOÁN BFS
    # =====================================

    def test_07_feeder_fault(self):

        result = simulate_fault(
            "fiber",
            self.feeder.id
        )

        self.assertEqual(
            result["affected_onts"], 8
        )

        self.assertEqual(
            result["affected_subscribers"], 8
        )

        self.assertEqual(
            result["online_after"], 42
        )

    def test_08_drop_fault(self):

        result = simulate_fault(
            "fiber",
            self.drop.id
        )

        self.assertEqual(
            result["affected_onts"], 1
        )

        self.assertEqual(
            result["affected_subscribers"], 1
        )

        self.assertEqual(
            result["online_after"], 49
        )

    def test_09_olt_fault(self):

        result = simulate_fault(
            "olt",
            self.olt.id
        )

        self.assertEqual(
            result["affected_onts"], 20
        )

        self.assertEqual(
            result["affected_subscribers"], 20
        )

        self.assertEqual(
            result["online_after"], 30
        )

    def test_10_simulation_does_not_change_database(self):

        original_status = self.feeder.status

        simulate_fault(
            "fiber",
            self.feeder.id
        )

        self.feeder.refresh_from_db()

        self.assertEqual(
            self.feeder.status,
            original_status
        )

    # =====================================
    # KIỂM THỬ DỮ LIỆU KHÔNG HỢP LỆ
    # =====================================

    def test_11_invalid_fault_type(self):

        with self.assertRaises(FaultSimulationError):

            simulate_fault(
                "invalid_type",
                self.feeder.id
            )

    def test_12_invalid_target(self):

        with self.assertRaises(FaultSimulationError):

            simulate_fault(
                "fiber",
                99999999
            )
