from django.urls import reverse


def test_all_primary_navigation_urls_resolve():
    named_urls = [
        ("core:landing", []),
        ("accounts:login", []),
        ("accounts:register", []),
        ("accounts:profile", []),
        ("dashboard:overview", []),
        ("classification:classify", []),
        ("classification:history", []),
        ("texture_analysis:lab", []),
        ("comparison:compare", []),
        ("fabric_library:list", []),
        ("model_management:performance", []),
        ("datasets:list", []),
        ("reports:hub", []),
        ("administration:panel", []),
    ]
    for name, args in named_urls:
        url = reverse(name, args=args)
        assert url.startswith("/")
