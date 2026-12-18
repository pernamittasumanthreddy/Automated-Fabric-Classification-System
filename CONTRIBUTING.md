# Contributing to TexVision

## Branch & Pull Request Conventions
- `feat/<scope>` for new Django modules, ML capabilities, or API endpoints
- `test/<scope>` for automated pytest coverage additions
- `docs/<scope>` for architecture, deployment, and dataset documentation
- `chore/<scope>` for CI workflows and repository maintenance

## Verification Checklist
1. Run `python manage.py check`
2. Run `python manage.py texvision_healthcheck`
3. Run `pytest -v` and ensure all tests pass with zero warnings
