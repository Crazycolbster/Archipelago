from BaseClasses import CollectionState
from test.general import setup_multiworld

from .base import OpenRCT2TestBase
from .. import OpenRCT2World, get_previous_region_from_OpenRCT2_location
from ..Options import SelectedScenario
from ..data.item_info import item_info

SCENARIOS = [name[len("option_"):] for name in dir(SelectedScenario)
             if name.startswith("option_") and not name.startswith("option_random")]
SEEDS = (1, 2)
# Ride categories, the "build restriction" option for them, and the item that lifts it when "unlockable"
RESTRICTIONS = (
    ("requires_height", "forbid_high_construction", "Allow High Construction"),
    ("requires_landscaping", "forbid_landscape_changes", "Allow Landscape Changes"),
)


def shop_ride_prereqs(world: OpenRCT2World):
    """(LocationID, ride) for every unlock shop slot that needs one specific ride built"""
    return [(slot["LocationID"], slot["RidePrereq"][1]) for slot in world.location_prices
            if slot["RidePrereq"] and slot["RidePrereq"][1] in item_info["Rides"] + item_info["stalls"]]


class TestForbiddenRides(OpenRCT2TestBase):
    """Rides a build restriction makes impossible must never be needed, in every scenario."""

    def generate(self, options: dict):
        for scenario in SCENARIOS:
            for seed in SEEDS:
                with self.subTest(scenario=scenario, seed=seed, **options):
                    multiworld = setup_multiworld(OpenRCT2World, seed=seed,
                                                  options={"scenario": scenario, **options})
                    yield multiworld, multiworld.worlds[1]

    def test_forbidden_rides_never_required(self) -> None:
        """With a restriction "on", affected rides stay out of the pool, the shop and the goal"""
        for ride_group, option, _ in RESTRICTIONS:
            for multiworld, world in self.generate({option: "on", "required_unique_rides": 20}):
                restricted = set(item_info[ride_group])
                if ride_group == "requires_height":  # only height has whole-pool removal
                    self.assertFalse(restricted & set(world.item_table), "restricted ride left in the item pool")
                self.assertFalse([ride for _, ride in shop_ride_prereqs(world) if ride in restricted],
                                 "shop slot requires a restricted ride")
                goal = world.fill_slot_data()["objectives"]["UniqueRides"][0]
                self.assertFalse(restricted & set(goal), "goal requires a restricted ride")

    def test_unlockable_restriction_in_logic(self) -> None:
        """With a restriction "unlockable", shop slots needing an affected ride also need the unlock item"""
        for ride_group, option, unlock in RESTRICTIONS:
            for multiworld, world in self.generate({option: "unlockable"}):
                gated = [location for location, ride in shop_ride_prereqs(world) if ride in item_info[ride_group]]
                if not gated:
                    continue
                without_unlock = CollectionState(multiworld)
                for item in multiworld.itempool:
                    if item.name != unlock:
                        without_unlock.collect(item, prevent_sweep=True)
                for location in gated:
                    region = multiworld.get_region(get_previous_region_from_OpenRCT2_location(location), 1)
                    self.assertFalse(region.entrances[0].access_rule(without_unlock),
                                     f"shop slot {location} is in logic without {unlock}")
