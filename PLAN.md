# Build Plan / Progress Checklist

Use this file to see exactly what's done if the build was interrupted.
Just tell a fresh Claude session "continue building from PLAN.md" and paste/upload this file.

- [x] 1. PLAN.md created
- [x] 2. mock_profiles/*.html — 3 mock profile pages
- [x] 3. app/models.py — Pydantic schema
- [x] 4. app/scraper.py — extraction logic
- [x] 5. app/main.py — FastAPI app (GET /mock/{id}, POST /extract, static mount)
- [x] 6. app/static/index.html — frontend demo
- [x] 7. requirements.txt, .gitignore, .env.example
- [x] 8. Dockerfile + deploy notes
- [x] 9. tests/test_scraper.py
- [x] 10. README.md
- [x] 11. Zipped and delivered

## Important scope note
This project intentionally targets **mock/synthetic profile pages that ship in this repo**,
not live linkedin.com. See README "Approach & Known Limitations" for why, and for what
would be involved in pointing this at a real source legally (official LinkedIn APIs,
licensed data providers).
