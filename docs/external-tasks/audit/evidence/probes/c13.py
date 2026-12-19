from pathlib import Path
import os
import shutil
import tempfile
from unittest.mock import patch

from mesonbuild.cmake.executor import CMakeExecutor
from mesonbuild.programs import ExternalProgram
from run_tests import run_configure_inprocess

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    executor = object.__new__(CMakeExecutor)
    executor.cmakebin = ExternalProgram("cmake", command=[shutil.which("cmake")])
    executor.extra_cmake_args = []
    executor.print_cmout = False
    executor.always_capture_stderr = True
    script = root / "probe.cmake"
    script.write_text('message(STATUS "tag=$ENV{FITTING_PROBE_TAG} argument=${FITTING_ARGUMENT}")\nfile(WRITE "${CMAKE_CURRENT_BINARY_DIR}/stamp" "$ENV{FITTING_PROBE_TAG}")\n')
    def invoke(tag, disable_cache=False, argument="one"):
        code, out, err = executor.call([f"-DFITTING_ARGUMENT={argument}", "-P", str(script)], root, dict(os.environ, FITTING_PROBE_TAG=tag), disable_cache=disable_cache)
        assert code==0,(out,err)
        stamp=root/"stamp"
        print(tag, disable_cache, out.strip(), "stamp", stamp.read_text() if stamp.exists() else None)
    invoke("A")
    invoke("B")
    (root/"stamp").unlink()
    invoke("B")
    invoke("B",True)
    invoke("B", argument="two")
    print("cache before failing configure",len(CMakeExecutor.class_cmake_cache))
    with patch("run_tests.mesonmain.run", side_effect=RuntimeError("probe")):
        try:
            run_configure_inprocess([],None,False)
        except RuntimeError:
            pass
    print("cache after failing configure",len(CMakeExecutor.class_cmake_cache))
