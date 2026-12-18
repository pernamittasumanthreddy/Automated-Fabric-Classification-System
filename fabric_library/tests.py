from django.test import TestCase
from fabric_library.models import FabricCategory


class FabricCategoryTests(TestCase):
    def test_slug_and_lists(self):
        cat = FabricCategory.objects.create(
            name="Raw Hemp",
            weave_type="Plain",
            fiber_origin="Bast",
            description="Durable bast textile.",
            characteristics="Slub yarn;Breathable;Matte",
            typical_applications="Apparel",
            advantages="Strong",
            limitations="Creases",
            care_instructions="Cold wash",
            common_garment_uses="Shirts;Trousers",
        )
        self.assertEqual(cat.slug, "raw-hemp")
        self.assertEqual(cat.characteristic_list, ["Slub yarn", "Breathable", "Matte"])
        self.assertEqual(cat.garment_use_list, ["Shirts", "Trousers"])
