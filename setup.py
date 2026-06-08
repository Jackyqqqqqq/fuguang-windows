"""浮光软件 — setup.py 安装脚本"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read() if f else ""

setup(
    name="fuguang",
    version="1.0.0",
    description="浮光软件 — Windows 效率工具集",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Fuguang",
    url="https://github.com/example/fuguang",
    packages=find_packages(exclude=["tests", "tests.*"]),
    python_requires=">=3.11",
    install_requires=[
        "PyQt6>=6.5",
        "Pillow>=10.0",
        "keyboard>=0.13.5",
        "pywin32>=306",
        "darkdetect>=0.8.0",
        "pyinstaller>=6.0",
        "pytest>=7.0",
    ],
    entry_points={
        "console_scripts": [
            "fuguang=fuguang.main:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Win32 (MS Windows)",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: Microsoft :: Windows",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Desktop Environment",
        "Topic :: Utilities",
    ],
)
