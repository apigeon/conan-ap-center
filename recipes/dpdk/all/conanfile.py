from conan import ConanFile
from conan.tools.layout import basic_layout
from conan.tools.build import check_min_cppstd, cross_building
from conan.tools.meson import Meson, MesonToolchain
from conan.tools.gnu import PkgConfigDeps
from conan.tools.files import chdir, collect_libs, copy, get, rename, rm, rmdir
from conan.tools.system.package_manager import Apk, Apt, Dnf, Yum, PacMan
from conan.tools.scm import Version
from conan.errors import ConanInvalidConfiguration
from conan.tools.env import VirtualBuildEnv
import sys
import subprocess
import os

required_conan_version = ">=1.64"

class DpdkConan(ConanFile):
    name = "dpdk"
    homepage = "https://dpdk.org"
    description = "libraries to accelerate packet processing workloads"
    topics = ("dpdk", "networking")
    url = "https://github.com/conan-io/conan-center-index"
    license = "BSD-3-Clause"
    package_type = "library"
    #generators = "VirtualBuildEnv", "VirtualRunEnv"
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
        "fPIC": [True, False]
        }
    default_options = {
        "shared": False,
        "fPIC": True
        }

    @property
    def _min_cppstd(self):
        return "11"

    @property
    def _compilers_minimum_version(self):
        return {
            "gcc": "5",
            "clang": "3.6",
        }

    def validate(self):
        if self.settings.os != "Linux":
            raise ConanInvalidConfiguration("DPDK is only supported on Linux")
        if self.settings.compiler.get_safe("cppstd"):
            check_min_cppstd(self, self._min_cppstd)
        minimum_version = self._compilers_minimum_version.get(str(self.settings.compiler), False)
        if minimum_version and Version(self.settings.compiler.version) < minimum_version:
            raise ConanInvalidConfiguration(
                f"{self.ref} requires C++{self._min_cppstd}, which your compiler does not support."
            )

    def source(self):
        get(self, **self.conan_data["sources"][self.version], strip_root=True)

    def layout(self):
        basic_layout(self, src_folder="src")

    def system_requirements(self):
        Apt(self).install(["python3-pyelftools"], update=True, check=True)

    def build_requirements(self):
        self.tool_requires("meson/1.8.2")
        if not self.conf.get("tools.gnu:pkg_config", check_type=str):
            self.tool_requires("pkgconf/2.1.0")

    def requirements(self):
        self.requires("libnuma/2.0.19")
        self.requires("libbsd/0.12.2")
        #self.requires("rdma-core/52.0")

    def generate(self):
        env = VirtualBuildEnv(self)
        env.generate()

        tc = MesonToolchain(self)
        tc.project_options["max_numa_nodes"] = "1"
        #tc.project_options["c_link_args"] = "-static"
        tc.project_options["auto_features"] = "disabled"
        #tc.project_options["default_library"] = "static" # if self.options.shared else "static"
        tc.project_options["max_lcores"] = "256"
        tc.project_options["b_lto"] = "false"
        tc.project_options["tests"] = "false"
        tc.project_options["disable_apps"] = "*"
        tc.project_options["enable_libs"] = "gso"
        tc.project_options["enable_kmods"] = "false"
        #tc.project_options["ibverbs_link"] = "static"
        tc.generate()
        if cross_building(self):
            tc = MesonToolchain(self, native=True)
            tc.generate()

        deps = PkgConfigDeps(self)
        deps.generate()

    def build(self):
        meson = Meson(self)
        meson.configure()
        meson.build()

    def package(self):
        copy(self, "*", os.path.join(self.source_folder, "license"), os.path.join(self.package_folder, "licenses"))
        meson = Meson(self)
        meson.install()

    def package_info(self):
        self.cpp_info.libs = collect_libs(self)

