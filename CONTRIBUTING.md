# Contributing to AI Document Search Platform 🚀

Thank you for your interest in contributing to our production-ready enterprise search system! To ensure a seamless contribution cycle, please follow these guidelines.

## Code of Conduct

By participating in this project, you agree to abide by our [Code of Conduct](CODE_OF_CONDUCT.md).

## Development Setup

Please refer to the setup instructions in the main [README.md](README.md) to install dependencies, configure Docker services, and start the local server.

### Guidelines for Contributions

1.  **Strict Linting & Typing:** We enforce static analysis. All backend code must pass Ruff (linting and formatting) and MyPy (strict type checks) without exceptions. Run:
    ```bash
    ruff check .
    ruff format --check .
    mypy .
    ```
2.  **Test-Driven Execution:** Any bug fix or new feature must be accompanied by relevant unit and/or integration tests. All existing and new tests must pass before submission:
    ```bash
    pytest
    ```
3.  **Semantic Commit Messages:** We follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/):
    *   `feat(scope):` A new feature.
    *   `fix(scope):` A bug fix.
    *   `docs(scope):` Documentation modifications.
    *   `style(scope):` Formatting, semi-colons, white spaces.
    *   `refactor(scope):` Code restructures that do not alter functionality.
    *   `perf(scope):` Code changes designed specifically for performance.
    *   `test(scope):` Adding/correcting tests.
    *   `chore(scope):` Miscellaneous updates (e.g., configuring CI pipelines).

## Pull Request Process

1.  Create a separate feature branch off `main` (e.g., `feat/auth-service` or `fix/rate-limiter`).
2.  Write your changes, keeping commits small and logically isolated.
3.  Ensure local validation passes (linting, static analysis, unit tests).
4.  Open a Pull Request with a clear title and description detailing the *why* and *how* of your changes using our PR template.
5.  Await pipeline confirmation and review.
