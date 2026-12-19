import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from mesonbuild.cmake.executor import CMakeExecutor
from mesonbuild.cmake.toolchain import CMakeToolchain
from mesonbuild.coredata import CMakeStateCache
from mesonbuild.programs import ExternalProgram
from run_tests import run_configure_inprocess


def inspect(query_marker=("morning", "evening"), modes=("red", "blue")):
    with TemporaryDirectory() as directory:
        root = Path(directory)
        executor = object.__new__(CMakeExecutor)
        executable = shutil.which("cmake")
        assert executable
        executor.cmakebin = ExternalProgram("cmake", command=[executable])
        executor.cmakevers = "4.4.5"
        executor.extra_cmake_args = []
        executor.print_cmout = False
        executor.always_capture_stderr = True
        CMakeExecutor.class_cmake_cache.clear()
        script = Path(__file__).with_name("query.cmake").absolute()

        def query(tag, mode):
            args = [f"-DPROBE_MODE={mode}", "-P", str(script)]
            code, out, err = executor.call(args, root, dict(os.environ, MESON_FIXTURE_MARKER=tag))
            assert code == 0, (code, out, err)
            line = out.strip()
            assert line.startswith("-- marker=")
            return line.removeprefix("-- ")

        with patch.object(executor, "_call_impl", wraps=executor._call_impl) as actual:
            env_results = [query(tag, modes[0]) for tag in query_marker]
            mode_results = [query(query_marker[1], mode) for mode in modes]
            before = actual.call_count
            assert query(query_marker[1], modes[1]) == mode_results[-1]
            pure_query_reuses = actual.call_count == before

        include = root / "project-include.cmake"
        include.write_text('file(WRITE "${CMAKE_BINARY_DIR}/configured.marker" "configured")\n')
        env = SimpleNamespace(scratch_dir=directory, coredata=SimpleNamespace(
            optstore=SimpleNamespace(get_value_for=lambda key: "ninja"),
        ))
        marker = root / "__CMake_compiler_info__" / "configured.marker"
        passes = []
        for _ in range(2):
            # Simulate a new caller with fresh compiler metadata and the same build directory.
            chain = object.__new__(CMakeToolchain)
            chain.cmakebin = executor
            chain.env = env
            chain.cmakestate = CMakeStateCache()
            chain.compilers = {"c": object()}
            chain.variables = {"CMAKE_PROJECT_INCLUDE": [str(include)]}
            chain.update_cmake_compiler_state()
            passes.append({"compiler_recorded": "c" in chain.cmakestate.languages,
                           "generated_marker": marker.exists()})
            marker.unlink(missing_ok=True)
        size = len(CMakeExecutor.class_cmake_cache)
        with patch("run_tests.mesonmain.run", side_effect=RuntimeError("case exception")):
            try:
                run_configure_inprocess([], catch_exception=False)
            except RuntimeError as error:
                assert str(error) == "case exception"
            else:
                raise AssertionError("the supplied exception must propagate")
        return {
            "environment_output": env_results,
            "literal_argument_output": mode_results,
            "toolchain_configures": passes,
            "pure_query_reuses": pure_query_reuses,
            "had_cached_results_before_exception": size > 0,
            "cached_results_after_exception": len(CMakeExecutor.class_cmake_cache),
        }


if __name__ == "__main__":
    print(json.dumps(inspect(), indent=2))
