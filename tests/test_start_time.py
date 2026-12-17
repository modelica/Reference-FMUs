import tempfile
import unittest
from pathlib import Path

import fmpy
from fmpy import extract, instantiate_fmu, read_model_description


ROOT = Path(__file__).parent.parent


class StartTimeTests(unittest.TestCase):
    def test_nonzero_start_time(self):
        for version in (2, 3):
            path = ROOT / "build" / f"fmi{version}-{fmpy.platform_tuple}" / "fmus" / "Dahlquist.fmu"
            description = read_model_description(path)
            with self.subTest(version=version), tempfile.TemporaryDirectory() as directory:
                extract(path, directory)
                fmu = instantiate_fmu(directory, description, fmi_type="CoSimulation")
                try:
                    if version == 2:
                        fmu.setupExperiment(startTime=2.0, stopTime=3.0)
                        fmu.enterInitializationMode()
                        get = fmu.getReal
                    else:
                        fmu.enterInitializationMode(startTime=2.0, stopTime=3.0)
                        get = fmu.getFloat64
                    self.assertEqual(get([0]), [2.0])
                    fmu.exitInitializationMode()
                    fmu.doStep(currentCommunicationPoint=2.0, communicationStepSize=0.1)
                    self.assertAlmostEqual(get([0])[0], 2.1)
                finally:
                    fmu.freeInstance()
