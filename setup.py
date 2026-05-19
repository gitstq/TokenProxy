#!/usr/bin/env python3
"""Setup script for TokenProxy."""
from setuptools import setup, find_packages

setup(
    name="tokenproxy",
    version="1.0.0",
    description="Lightweight LLM Token Consumption Intelligent Optimization Proxy Engine",
    long_description=open("README.md", encoding="utf-8").read() if __import__('os').path.exists("README.md") else "",
    long_description_content_type="text/markdown",
    author="TokenProxy Team",
    license="MIT",
    python_requires=">=3.8",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    entry_points={
        "console_scripts": [
            "tokenproxy=tokenproxy.cli:main",
        ],
    },
    extras_require={
        "httpx": ["httpx>=0.24.0"],
        "dev": ["pytest>=7.0", "pytest-cov>=4.0"],
    },
)
