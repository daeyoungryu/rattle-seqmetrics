"""The wheel includes a separate Linux executable. There is no CPython ABI dependency."""

from pathlib import Path

from setuptools import setup
from setuptools.command.bdist_wheel import bdist_wheel
from setuptools.command.build_py import build_py


class LinuxWheel(bdist_wheel):
    def finalize_options(self):
        super().finalize_options()
        self.root_is_pure = False

    def get_tag(self):
        return "py3", "none", "linux_x86_64"


class BuildWithWorker(build_py):
    def run(self):
        base = Path("rattle_seqmetrics")
        if (
            not (base / "_seqmetrics").is_file()
            or not (base / "notices/rattle/LICENSE").is_file()
        ):
            raise RuntimeError(
                "Run 'make engine' with the pinned rattle-run toolchain first"
            )
        super().run()


setup(
    cmdclass={"bdist_wheel": LinuxWheel, "build_py": BuildWithWorker},
    package_data={"rattle_seqmetrics": ["_seqmetrics", "notices/**/*"]},
)
