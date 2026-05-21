from setuptools import setup, Extension
from setuptools.command.build_ext import build_ext
import sys
import os

ext_modules = [
    Extension(
        'fft_ext',
        ['cpp/fft_bindings.cpp'],
        include_dirs=['cpp'],
        language='c++',
        extra_compile_args=['-std=c++17', '-O3'],
    ),
    Extension(
        'hilbert_ext',
        ['cpp/hilbert_bindings.cpp'],
        include_dirs=['cpp'],
        language='c++',
        extra_compile_args=['-std=c++17', '-O3'],
    ),
]

setup(
    name='analytics-engine',
    version='1.0.0',
    author='Industrial Health Monitoring',
    description='Analytics engine with C++ FFT and Hilbert extensions',
    ext_modules=ext_modules,
    install_requires=[
        'numpy>=1.26.0',
        'pybind11>=2.11.0',
    ],
    setup_requires=['pybind11>=2.11.0'],
)
