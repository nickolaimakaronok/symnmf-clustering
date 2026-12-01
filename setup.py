from setuptools import setup, Extension

module = Extension(
    'symnmfmodule',
    sources=['symnmfmodule.c', 'symnmf.c'],
    include_dirs=['.'],
    libraries=['m']
)

setup(
    name='symnmfmodule',
    version='1.0',
    ext_modules=[module]
)