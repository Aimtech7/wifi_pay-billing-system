# Aimtech Hotspot - Automated Testing Guide

The test suite uses `pytest`, `pytest-asyncio`, and `httpx` to test application routes, database models, payment providers, and mock router services without physical hardware or external API calls.

## Running Tests
```bash
cd aimtech-hotspot/backend
pytest -v
```
