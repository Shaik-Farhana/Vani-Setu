# Vani-Setu Tests

Comprehensive test suite for the Vani-Setu platform.

## Structure

- `unit/`: Unit tests for individual functions and components
- `property/`: Property-based tests using hypothesis and fast-check
- `integration/`: End-to-end integration tests

## Running Tests

### Python Tests (Backend)

```bash
cd backend
pytest ../tests/unit/
pytest ../tests/property/
```

### TypeScript Tests (Frontend)

```bash
cd frontend
npm test
```

## Property-Based Testing

Property tests validate universal correctness properties across randomized inputs. Each test references a specific property from the design document.

Minimum 100 iterations per property test.
