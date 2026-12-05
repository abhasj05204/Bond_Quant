from dataclasses import FrozenInstanceError, replace
from datetime import date, datetime
from decimal import Decimal
import unittest

from bondquant.domain.bond import BondTerms
from bondquant.domain.conventions import BondKind, CouponFrequency, DayCount
from bondquant.domain.errors import InputError


FIXED = {
    "bond_id": "DEMO-001", "currency": "INR", "kind": "fixed_rate",
    "face_value": "10000", "coupon_rate": "0.08", "issue_date": "2026-01-01",
    "maturity_date": "2031-01-01", "frequency": "semiannual", "day_count": "ACT/365F",
}


class BondTermsTests(unittest.TestCase):
    def test_fixed_terms(self):
        bond = BondTerms.from_mapping(FIXED)
        self.assertEqual(bond.kind, BondKind.FIXED)
        self.assertEqual(bond.frequency.payments_per_year, 2)
        self.assertEqual(bond.face_value, Decimal("10000"))
        self.assertEqual(bond.maturity_date, date(2031, 1, 1))
        self.assertEqual(bond.redemption_factor, Decimal(1))
        with self.assertRaises(FrozenInstanceError):
            bond.face_value = Decimal(1)

    def test_zero_coupon(self):
        bond = BondTerms.from_mapping(FIXED | {"kind": "zero_coupon", "coupon_rate": 0, "frequency": "none"})
        self.assertEqual(bond.frequency, CouponFrequency.NONE)
        self.assertEqual(bond.coupon_rate, Decimal(0))
        for change in ({"coupon_rate": "0.05"}, {"frequency": "annual"},
                       {"end_of_month": True}, {"day_count": "ACT/ACT ICMA"},
                       {"first_coupon_date": "2026-07-01"}):
            with self.subTest(change=change), self.assertRaises(InputError):
                replace(bond, **change)

    def test_irregular_period_terms(self):
        bond = BondTerms.from_mapping(FIXED | {"first_coupon_date": "2026-04-15",
                                               "penultimate_coupon_date": "2030-10-15",
                                               "day_count": "ACT/ACT ICMA",
                                               "business_day": "modified_following"})
        self.assertEqual(bond.day_count, DayCount.ACT_ACT_ICMA)
        self.assertEqual(bond.first_coupon_date, date(2026, 4, 15))

    def test_single_coupon_period(self):
        bond = BondTerms.from_mapping(FIXED | {"first_coupon_date": FIXED["maturity_date"]})
        self.assertEqual(bond.first_coupon_date, bond.maturity_date)

    def test_invalid_terms(self):
        changes = ({"face_value": 0}, {"face_value": -100}, {"face_value": 100.0},
                   {"coupon_rate": "-0.01"}, {"coupon_rate": "11"}, {"coupon_rate": 0},
                   {"coupon_rate": 0.08}, {"frequency": "none"}, {"frequency": "weekly"},
                   {"kind": "floating_rate"}, {"currency": "inr"}, {"currency": "₹"},
                   {"bond_id": ""}, {"maturity_date": FIXED["issue_date"]},
                   {"issue_date": "20260101"}, {"issue_date": datetime(2026, 1, 1)},
                   {"maturity_date": "2030-02-29"}, {"day_count": "ACT/366"},
                   {"business_day": "anything"}, {"end_of_month": 1},
                   {"redemption_factor": 0}, {"calendar_id": ""},
                   {"first_coupon_date": "2025-12-31"}, {"penultimate_coupon_date": "2031-01-01"},
                   {"first_coupon_date": "2030-07-01", "penultimate_coupon_date": "2030-01-01"})
        for change in changes:
            with self.subTest(change=change), self.assertRaises(InputError):
                BondTerms.from_mapping(FIXED | change)

    def test_structured_errors(self):
        with self.assertRaises(InputError) as error:
            BondTerms.from_mapping(FIXED | {"face_value": 0})
        self.assertEqual(error.exception.as_dict()["field"], "face_value")
        with self.assertRaises(InputError) as error:
            BondTerms.from_mapping(FIXED | {"typo": 0})
        self.assertEqual(error.exception.code, "unknown_field")
        with self.assertRaises(InputError) as error:
            BondTerms.from_mapping({})
        self.assertEqual(error.exception.code, "missing_field")

    def test_direct_constructor_cannot_bypass_validation(self):
        bond = BondTerms.from_mapping(FIXED)
        with self.assertRaises(InputError):
            replace(bond, face_value=Decimal("-1"))
