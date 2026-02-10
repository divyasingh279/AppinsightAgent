from setuptools import setup, find_packages

setup(
    name="appinsight-agent",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "mcp>=0.9.0",
        "anthropic>=0.18.0",
        "azure-monitor-query>=1.3.0",
        "azure-identity>=1.15.0",
        "azure-eventgrid>=4.18.0",
        "python-dotenv>=1.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=8.0.0",
            "pytest-asyncio>=0.23.0",
            "black>=24.0.0",
            "ruff>=0.1.0",
            "mypy>=1.8.0",
        ],
    },
    python_requires=">=3.9",
)
