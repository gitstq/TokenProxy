# Contributing to TokenProxy

Thank you for your interest in contributing to TokenProxy! This document provides guidelines for contributing.

## How to Contribute

### Reporting Bugs

1. Check if the bug has already been reported in [Issues](../../issues)
2. If not, create a new issue with:
   - Clear description of the bug
   - Steps to reproduce
   - Expected vs actual behavior
   - Your environment (OS, Python version, etc.)

### Submitting Pull Requests

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Make your changes
4. Add tests for new functionality
5. Run tests: `python -m pytest tests/ -v`
6. Commit with conventional commit messages:
   - `feat: add new feature`
   - `fix: resolve bug`
   - `docs: update documentation`
   - `refactor: code refactoring`
   - `test: add/update tests`
7. Push to your fork: `git push origin feature/your-feature-name`
8. Create a Pull Request

### Code Style

- Follow PEP 8 conventions
- Add docstrings to all public functions and classes
- Keep functions focused and small
- Add type hints where appropriate

### Development Setup

```bash
# Clone the repository
git clone https://github.com/gitstq/TokenProxy.git
cd TokenProxy

# Install in development mode
pip install -e ".[dev]"

# Run tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=tokenproxy --cov-report=term-missing
```

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
