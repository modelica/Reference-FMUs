import tempfile
import unittest
from pathlib import Path

import fmpy
from fmpy import extract, instantiate_fmu, read_model_description


ROOT = Path(__file__).parent.parent


class BatchedReadTests(unittest.TestCase):
    def test_batched_values(self):
        path = ROOT / "build" / f"fmi2-{fmpy.platform_tuple}" / "fmus" / "Feedthrough.fmu"
        description = read_model_description(path)
        with tempfile.TemporaryDirectory() as directory:
            extract(path, directory)
            fmu = instantiate_fmu(directory, description, fmi_type="CoSimulation")
            try:
                fmu.setupExperiment()
                fmu.enterInitializationMode()
                fmu.setReal([5, 6], [1.25, 2.5])
                fmu.setInteger([19], [7])
                fmu.setString([29], ["hello"])
                self.assertEqual(fmu.getReal([5, 6]), [1.25, 2.5])
                self.assertEqual(fmu.getInteger([19, 20]), [7, 7])
                self.assertEqual(fmu.getString([29, 30]), [b"hello", b"hello"])
                self.assertEqual(fmu.getReal([]), [])
            finally:
                fmu.freeInstance()
