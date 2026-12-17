import tempfile
import unittest
from ctypes import byref, c_bool, c_double
from pathlib import Path

import fmpy
from fmpy import extract, instantiate_fmu, read_model_description


ROOT = Path(__file__).parent.parent


class EventOutputTests(unittest.TestCase):
    def test_event_and_integrator_outputs(self):
        for model in ("Dahlquist", "Stair"):
            path = ROOT / "build" / f"fmi3-{fmpy.platform_tuple}" / "fmus" / f"{model}.fmu"
            description = read_model_description(path)
            with self.subTest(model=model), tempfile.TemporaryDirectory() as directory:
                extract(path, directory)
                fmu = instantiate_fmu(directory, description, fmi_type="ModelExchange")
                try:
                    fmu.enterInitializationMode()
                    fmu.exitInitializationMode()
                    flags = [c_bool(True) for _ in range(5)]
                    next_time = c_double(10.0)
                    fmu.fmi3UpdateDiscreteStates(
                        fmu.component, *(byref(flag) for flag in flags), byref(next_time)
                    )
                    expected_flags = [False, False, False, False, model == "Stair"]
                    self.assertEqual([flag.value for flag in flags], expected_flags)
                    self.assertEqual(next_time.value, 1.0 if model == "Stair" else 0.0)
                    fmu.enterContinuousTimeMode()
                    enter_event = c_bool(True)
                    terminate = c_bool(True)
                    fmu.fmi3CompletedIntegratorStep(
                        fmu.component, True, byref(enter_event), byref(terminate)
                    )
                    self.assertFalse(enter_event.value)
                    self.assertFalse(terminate.value)
                finally:
                    fmu.freeInstance()
