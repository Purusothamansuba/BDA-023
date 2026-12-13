# API Reference — BDA-023

See [../API_DOCUMENTATION.md](../API_DOCUMENTATION.md) for the complete endpoint table. All 7 endpoints are defined in `main/app/backend/main.py`:
- `GET /api/health`
- `GET /api/overview`
- `GET /api/crops/{crop}`
- `GET /api/climate/{crop}`
- `GET /api/districts?crop={crop}`
- `GET /api/districts/{crop}/{state_code}/{dist_code}`
- `GET /api/geography/{crop}`
