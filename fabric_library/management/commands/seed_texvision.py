from django.conf import settings
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

from accounts.models import UserProfile
from datasets.models import FabricDataset
from fabric_library.models import FabricCategory
from ml_pipeline.dataset_utils import inspect_dataset_directory
from model_management.models import ModelVersion


FABRIC_CATALOG = [
    {
        "name": "Cotton",
        "slug": "cotton",
        "weave_type": "Plain Weave / Knit / Twill",
        "fiber_origin": "Natural Cellulosic Seed Fiber",
        "description": (
            "Cotton is a soft, breathable natural cellulose fiber harvested from Gossypium seed bolls. "
            "Spun into staple yarns and woven or knitted across countless fabric weights, it exhibits a matte "
            "or lightly mercerized finish with fine, even thread intersections."
        ),
        "characteristics": (
            "Matte natural surface with subtle staple fiber halo;"
            "Even orthogonal warp and weft intersections in plain weaves;"
            "High moisture absorbency and soft hand feel;"
            "Prone to creasing unless finished or blended"
        ),
        "typical_applications": "Everyday shirting, poplin, jersey knits, bed linens, medical gauze, and canvas workwear.",
        "advantages": "Breathable, hypoallergenic, durable when wet, easy to dye and launder.",
        "limitations": "Wrinkles easily, susceptible to shrinkage if unpre-shrunk, slower drying than synthetics.",
        "care_instructions": "Machine wash warm or cool on gentle cycle; tumble dry low or line dry; medium-high steam iron while slightly damp.",
        "common_garment_uses": "Dress shirts;T-shirts;Chinos;Undergarments;Summer dresses;Bed sheeting",
        "reference_image_static": "images/fabrics/cotton.jpg",
        "display_order": 1,
    },
    {
        "name": "Silk",
        "slug": "silk",
        "weave_type": "Habotai / Charmeuse / Crepe / Twill",
        "fiber_origin": "Natural Protein Filament (Bombyx mori)",
        "description": (
            "Silk is a continuous natural protein filament produced by silkworms. Its triangular prism-like "
            "fiber cross-section refracts light at varied angles, giving woven silk a signature luminous sheen, "
            "fluid drape, and ultra-fine thread density."
        ),
        "characteristics": (
            "Lustrous, pearlescent surface reflection across soft folds;"
            "Ultra-fine, tightly packed continuous filament yarns;"
            "Fluid, liquid-like drape with minimal bulk;"
            "Smooth tactile hand with crisp or supple finish depending on weave"
        ),
        "typical_applications": "Luxury eveningwear, neckties, scarves, lingerie, linings, and archival couture.",
        "advantages": "High tensile strength for its weight, natural thermoregulation, exceptional sheen and drape.",
        "limitations": "Sensitive to perspiration, UV sunlight, alkaline detergents, and water spotting.",
        "care_instructions": "Dry clean or hand wash gently in cool water with pH-neutral silk detergent; never wring; press inside-out on low silk setting.",
        "common_garment_uses": "Blouses;Evening gowns;Scarves;Ties;Luxury sleepwear;Coat linings",
        "reference_image_static": "images/fabrics/silk.jpg",
        "display_order": 2,
    },
    {
        "name": "Denim",
        "slug": "denim",
        "weave_type": "3x1 or 2x1 Warp-Faced Twill",
        "fiber_origin": "Natural Cellulosic (Typically Ring-Spun Cotton)",
        "description": (
            "Denim is a sturdy warp-faced twill textile traditionally woven with indigo-dyed warp yarns and "
            "undyed ecru weft yarns. Its diagonal wale lines and high yarn linear density give it distinct "
            "structural rigidity and characteristic surface fading over wear."
        ),
        "characteristics": (
            "Distinct diagonal twill ridges running across the fabric face;"
            "High contrast between dyed warp threads and pale weft intersections;"
            "Heavy-to-midweight dense weave structure;"
            "Visible twill grain even at macro close-up scale"
        ),
        "typical_applications": "Jeans, workwear jackets, aprons, heavy utility bags, and structured upholstery.",
        "advantages": "High abrasion resistance, long service life, structured silhouette, develops unique patina.",
        "limitations": "Heavy when wet, slower to dry, raw indigo can transfer (crocking) onto light surfaces.",
        "care_instructions": "Wash inside-out in cold water with mild detergent; avoid bleach; hang dry away from direct heat to preserve indigo depth.",
        "common_garment_uses": "Jeans;Chore jackets;Overalls;Work shirts;Skirts",
        "reference_image_static": "images/fabrics/denim.jpg",
        "display_order": 3,
    },
    {
        "name": "Linen",
        "slug": "linen",
        "weave_type": "Open Plain Weave / Slub Plain",
        "fiber_origin": "Natural Bast Fiber (Flax Plant)",
        "description": (
            "Linen is woven from long bast fibers extracted from the stalk of the flax plant. It is recognized "
            "visually by irregular yarn thickness (natural slubs), a crisp dry hand, and visible spacing "
            "between warp and weft yarns that promotes high airflow."
        ),
        "characteristics": (
            "Characteristic irregular yarn thickness and organic slub nodules;"
            "Crisp, dry matte surface with low surface fuzz;"
            "Breathable open plain-weave grid;"
            "Sharp, sculptural creasing behavior"
        ),
        "typical_applications": "Warm-weather suiting, resort shirting, table linens, drapery, and archival bookbinding.",
        "advantages": "Exceptional heat dissipation and moisture wicking, strong natural fiber, softens gracefully with laundering.",
        "limitations": "Creases readily, lower elasticity than wool or knits, requires careful pressing.",
        "care_instructions": "Machine wash cool or lukewarm on gentle cycle; line dry or tumble low while damp; steam press at medium-high heat.",
        "common_garment_uses": "Summer suits;Relaxed shirts;Trousers;Tunics;Tablecloths",
        "reference_image_static": "images/fabrics/linen.jpg",
        "display_order": 4,
    },
    {
        "name": "Wool",
        "slug": "wool",
        "weave_type": "Twill / Tweed / Jersey Knit / Felt",
        "fiber_origin": "Natural Keratin Animal Fiber",
        "description": (
            "Wool comprises crimped keratin fibers sheared primarily from sheep. Its natural three-dimensional "
            "crimp traps insulating air pockets, creating lofty yarns with a soft surface halo in woolens "
            "or sleek, crisp diagonal lines in worsted suiting."
        ),
        "characteristics": (
            "Lofty crimped yarns with visible micro-fiber halo or melange blend;"
            "Rich depth of tone in heather or tweed weaves;"
            "Natural elasticity and wrinkle recovery;"
            "Soft matte light diffusion across yarn crowns"
        ),
        "typical_applications": "Tailored suiting, knitwear, overcoats, winter blankets, and acoustic felts.",
        "advantages": "High thermal insulation even when damp, natural odor resistance, elastic crease recovery.",
        "limitations": "Can shrink and felt under heat plus agitation; requires protection against clothes moths.",
        "care_instructions": "Dry clean tailored garments; hand wash knitwear in cool water with wool wash; reshape and dry flat.",
        "common_garment_uses": "Tailored blazers;Sweaters;Overcoats;Trousers;Scarves",
        "reference_image_static": "images/fabrics/wool.jpg",
        "display_order": 5,
    },
    {
        "name": "Polyester",
        "slug": "polyester",
        "weave_type": "Micro-Twill / Interlock / Taffeta",
        "fiber_origin": "Synthetic Polymer Filament (PET)",
        "description": (
            "Polyester is a petroleum- or recycled-PET-derived synthetic filament or staple fiber. Engineered "
            "extrusion produces highly uniform yarn diameters, crisp geometric weaves, and high dimensional stability."
        ),
        "characteristics": (
            "Highly uniform yarn thickness free of natural slubs;"
            "Subtle technical sheen or engineered matte micro-finish;"
            "Consistent tight weave geometry;"
            "High crease recovery and low moisture retention"
        ),
        "typical_applications": "Technical outerwear, activewear, pleated skirts, blended suiting, and industrial filtration.",
        "advantages": "Quick-drying, wrinkle-resistant, colorfast, durable, and resistant to stretching or shrinking.",
        "limitations": "Lower breathability than natural cellulose, prone to static buildup and oil-based staining.",
        "care_instructions": "Machine wash warm or cold; tumble dry low; avoid high iron temperatures that can glaze or melt fibers.",
        "common_garment_uses": "Performance activewear;Shell jackets;Pleated dresses;Workwear blends",
        "reference_image_static": "images/fabrics/polyester.jpg",
        "display_order": 6,
    },
    {
        "name": "Velvet",
        "slug": "velvet",
        "weave_type": "Cut Warp-Pile Weave",
        "fiber_origin": "Silk, Viscose, Cotton, or Polyester Pile",
        "description": (
            "Velvet is a tufted cut-pile woven textile where extra warp threads are sheared evenly to form a "
            "dense upright nap. Directional pile orientation causes dramatic light absorption in shadow zones "
            "and rich luminous highlights along draped crests."
        ),
        "characteristics": (
            "Dense upright cut-pile nap with directional shading (nap effect);"
            "High contrast between deep light-absorbing valleys and bright fold highlights;"
            "Plush, cushioned tactile surface;"
            "Minimal visible underlying ground weave"
        ),
        "typical_applications": "Eveningwear, luxury upholstery, theatrical drapery, jewelry linings, and footwear.",
        "advantages": "Unmatched depth of color, plush hand feel, rich visual drama under directional lighting.",
        "limitations": "Pile can crush under sustained pressure; delicate to clean depending on fiber content.",
        "care_instructions": "Dry clean recommended for silk/rayon velvet; steam lightly from the reverse side without pressing flat.",
        "common_garment_uses": "Evening blazers;Cocktail dresses;Capes;Decorative cushions",
        "reference_image_static": "images/fabrics/velvet.jpg",
        "display_order": 7,
    },
    {
        "name": "Nylon",
        "slug": "nylon",
        "weave_type": "Ripstop / Taffeta / Tricot",
        "fiber_origin": "Synthetic Polyamide Filament",
        "description": (
            "Nylon is a high-tenacity polyamide fiber valued for exceptional strength-to-weight ratio and abrasion "
            "resistance. In woven outerwear and ripstop grids, reinforced thicker grid yarns cross smooth base filaments."
        ),
        "characteristics": (
            "Smooth synthetic filament base often paired with crosshatch ripstop grids;"
            "Crisp semi-gloss technical surface reflection;"
            "Uniform high-density weave free of organic fiber fuzz;"
            "Lightweight, tightly sealed structure"
        ),
        "typical_applications": "Windbreakers, technical packs, hosiery, parachute cloth, and outdoor gear.",
        "advantages": "Exceptional tensile strength, abrasion resistance, lightweight, and rapid drying.",
        "limitations": "Degrades under prolonged UV exposure, low moisture absorption, heat sensitive.",
        "care_instructions": "Machine wash cold on gentle cycle; air dry; do not iron directly or bleach.",
        "common_garment_uses": "Windbreakers;Down jacket shells;Active leggings;Swimwear",
        "reference_image_static": "images/fabrics/nylon.jpg",
        "display_order": 8,
    },
    {
        "name": "Leather",
        "slug": "leather",
        "weave_type": "Non-Woven Tanned Hide / Pebble Grain",
        "fiber_origin": "Natural Animal Hide (Collagen Matrix)",
        "description": (
            "Leather is a durable, non-woven material produced by tanning animal hides. Unlike woven or knitted "
            "textiles, leather exhibits an organic cellular pebble grain, natural follicle pores, and continuous "
            "surface creases without yarn intersections."
        ),
        "characteristics": (
            "Non-woven organic pebble grain and irregular pore topology;"
            "Absence of warp/weft thread intersections or knit loops;"
            "Semi-matte to burnished specular sheen;"
            "Natural crease lines across flexible folds"
        ),
        "typical_applications": "Outerwear jackets, footwear, saddlery, handbags, and architectural upholstery.",
        "advantages": "Extreme durability, wind resistance, molds to the wearer over time.",
        "limitations": "Sensitive to excessive moisture and drying heat; requires periodic conditioning.",
        "care_instructions": "Wipe clean with a damp cloth; apply leather conditioner sparingly; store away from radiators and direct sun.",
        "common_garment_uses": "Moto jackets;Boots;Belts;Gloves;Structured bags",
        "reference_image_static": "images/fabrics/leather.jpg",
        "display_order": 9,
    },
    {
        "name": "Satin",
        "slug": "satin",
        "weave_type": "4-over-1 or Long-Float Satin Weave",
        "fiber_origin": "Silk, Polyester, Acetate, or Nylon",
        "description": (
            "Satin refers to a weave structure characterized by four or more warp yarns floating over a single weft "
            "yarn before interlacing. This minimized interlacing creates an uninterrupted glossy face and a "
            "contrasting matte crepe or plain reverse."
        ),
        "characteristics": (
            "High specular mirror-like sheen along curved drapes;"
            "Long uninterrupted surface yarn floats with minimal visible cross-points;"
            "Distinct contrast between lustrous face and matte reverse side;"
            "Ultra-smooth, low-friction surface"
        ),
        "typical_applications": "Bridalwear, formal gowns, linings, ballet slippers, and luxury bedding.",
        "advantages": "Radiant light reflection, smooth skin contact, graceful bias drape.",
        "limitations": "Long surface floats are vulnerable to snagging and abrasion.",
        "care_instructions": "Follow fiber-specific care (dry clean silk satin; gentle cool wash for polyester satin); press low on reverse.",
        "common_garment_uses": "Bridal gowns;Slip dresses;Lapels;Lingerie;Linings",
        "reference_image_static": "images/fabrics/satin.jpg",
        "display_order": 10,
    },
]


def sync_supported_categories():
    """Update FabricCategory.is_supported_by_model strictly from the currently active ModelVersion."""
    active_model = ModelVersion.objects.filter(is_active=True).order_by("-created_at").first()
    if active_model and active_model.class_names:
        supported_lower = {c.strip().lower() for c in active_model.class_names}
        for cat in FabricCategory.objects.all():
            is_sup = (cat.slug.lower() in supported_lower) or (cat.name.lower() in supported_lower)
            if cat.is_supported_by_model != is_sup:
                cat.is_supported_by_model = is_sup
                cat.save(update_fields=["is_supported_by_model", "updated_at"])
    else:
        FabricCategory.objects.update(is_supported_by_model=False)


class Command(BaseCommand):
    help = "Seed TexVision Fabric Knowledge Library, inspect local dataset, and optionally create starter accounts."

    def add_arguments(self, parser):
        parser.add_argument("--with-demo-users", action="store_true", help="Create demo admin and analyst users if absent.")

    def handle(self, *args, **options):
        for item in FABRIC_CATALOG:
            FabricCategory.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "name": item["name"],
                    "weave_type": item["weave_type"],
                    "fiber_origin": item["fiber_origin"],
                    "description": item["description"],
                    "characteristics": item["characteristics"],
                    "typical_applications": item["typical_applications"],
                    "advantages": item["advantages"],
                    "limitations": item["limitations"],
                    "care_instructions": item["care_instructions"],
                    "common_garment_uses": item["common_garment_uses"],
                    "reference_image_static": item["reference_image_static"],
                    "display_order": item["display_order"],
                },
            )
        sync_supported_categories()
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(FABRIC_CATALOG)} Fabric Knowledge Library categories."))

        # Register / refresh primary dataset record if dataset directory exists
        dataset_root = settings.DATASET_ROOT_DIR
        if dataset_root.exists():
            info = inspect_dataset_directory(dataset_root, min_images_per_class_train=settings.MIN_DATASET_IMAGES_PER_CLASS)
            FabricDataset.objects.update_or_create(
                slug="texvision-core-textiles",
                defaults={
                    "name": "TexVision Core Textile Dataset",
                    "description": "Structured train/validation/test fabric swatch collection (chronologically separated splits).",
                    "root_path": str(dataset_root),
                    "status": info["status"],
                    "total_images": info["total_images"],
                    "train_count": info["split_totals"]["train"],
                    "validation_count": info["split_totals"]["validation"],
                    "test_count": info["split_totals"]["test"],
                    "class_names": info["class_names"],
                    "class_distribution": info["class_distribution"],
                    "class_imbalance_warnings": info["warnings"],
                    "validation_errors": info["errors"],
                    "is_active": True,
                },
            )
            self.stdout.write(self.style.SUCCESS(f"Synced dataset status: {info['status']} ({info['total_images']} images)"))

        if options.get("with_demo_users"):
            admin_user, created = User.objects.get_or_create(
                username="admin",
                defaults={
                    "email": "admin@texvision.local",
                    "first_name": "Elena",
                    "last_name": "Vance",
                    "is_staff": True,
                    "is_superuser": True,
                },
            )
            if created:
                admin_user.set_password("TexVisionAdmin!2026")
                admin_user.save()
                admin_user.profile.role = UserProfile.ROLE_ADMIN
                admin_user.profile.organization = "TexVision Materials Lab"
                admin_user.profile.job_title = "Lead Textile Architect"
                admin_user.profile.save()

            analyst_user, created_a = User.objects.get_or_create(
                username="analyst",
                defaults={
                    "email": "analyst@texvision.local",
                    "first_name": "Marcus",
                    "last_name": "Kerr",
                },
            )
            if created_a:
                analyst_user.set_password("TexVisionAnalyst!2026")
                analyst_user.save()
                analyst_user.profile.role = UserProfile.ROLE_ANALYST
                analyst_user.profile.organization = "Atelier Quality Inspection"
                analyst_user.profile.job_title = "Senior Textile Inspector"
                analyst_user.profile.save()

            self.stdout.write(self.style.SUCCESS("Verified demo users (admin / analyst)."))
