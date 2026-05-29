"""
Setup configuration for interface-fault-ticket-generator package.
"""
from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="interface-fault-ticket-generator",
    version="1.0.0",
    author="Interface Fault Ticket Generator Team",
    author_email="contact@example.com",
    description="接口故障工单自动生成器 - 对接 HIS/EMR/LIS/PACS 接口日志，输入错误码和时间范围，自动归类为「业务语义+可能责任方+建议排查顺序」，生成可直接粘贴进工单系统的结构化工单描述。",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/example/interface-fault-ticket-generator",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Healthcare Industry",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=[
        "pyyaml>=6.0",
        "rich>=13.0.0",
        "fastapi>=0.100.0",
        "uvicorn>=0.23.0",
        "pydantic>=2.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "interface-ticket-gen=cli:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)