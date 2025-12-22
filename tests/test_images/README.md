# Test Images Directory

This directory contains images generated during test runs.

## Purpose
When tests with the `@pytest.mark.saves_images` marker run, they save actual image files here so you can view them and verify they were generated correctly.

## Running Tests That Save Images

### Run only tests that save images:
```bash
pytest -m saves_images
```

### Run tests with live API (requires GEMINI_API_KEY):
```bash
pytest -m "saves_images and live_api"
```

### Run all image generator tests:
```bash
pytest tests/test_image_generator.py -v
```

## Test Images

Images saved here include:
- Mock-generated test images
- Real API-generated images (if live_api tests run)
- Integration test outputs

## Cleanup

You can safely delete images in this directory - they're regenerated during tests.

