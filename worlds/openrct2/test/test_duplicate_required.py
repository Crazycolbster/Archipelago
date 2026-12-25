from .base import OpenRCT2TestBase


class TestDuplicateRequired(OpenRCT2TestBase):
    """The Unique Rides goal must never ask for the same ride twice."""
    options = {
        "required_unique_rides": 20,
    }

    def test_duplicate_required(self) -> None:
        """Ensures the objective list sent to the game has no duplicate rides"""
        objectives = self.world.fill_slot_data()["objectives"]
        rides = objectives["UniqueRides"][0]
        self.assertTrue(rides, "Unique Rides goal was enabled but no rides were chosen")
        self.assertLessEqual(len(rides), 20)
        self.assertEqual(len(rides), len(set(rides)), f"Duplicates found: {rides}")
