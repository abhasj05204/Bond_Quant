import unittest

from bondquant.elasticity.data import DemandDataset, Observation
from bondquant.domain.errors import InputError


def dataset():
    return DemandDataset.from_mapping({"bond_id": "SYN-FIXED-01", "currency": "INR",
        "source": "synthetic", "price_basis": "clean_per_100", "observations": [
            {"date": "2026-01-01", "price": "80", "quantity": "125"},
            {"date": "2026-01-02", "price": "100", "quantity": "100"},
            {"date": "2026-01-03", "price": "125", "quantity": "80"}]})


class DemandDataTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(len(dataset().observations), 3)

    def test_invalid_observations(self):
        for price, quantity in ((0, 1), (1, 0), (-1, 1), ("NaN", 1), (1.2, 1)):
            with self.assertRaises(InputError):
                Observation("2026-01-01", price, quantity)

    def test_invalid_dataset(self):
        from dataclasses import replace
        data = dataset()
        for rows in (data.observations[:2], tuple(reversed(data.observations)),
                     tuple(replace(row, price=data.observations[0].price) for row in data.observations)):
            with self.assertRaises(InputError):
                replace(data, observations=rows)
