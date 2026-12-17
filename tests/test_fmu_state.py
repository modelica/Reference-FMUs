import tempfile
import unittest
from pathlib import Path

import fmpy
from fmpy import extract, instantiate_fmu, read_model_description
from fmpy.fmi1 import FMICallException


ROOT = Path(__file__).parent.parent


class FMUStateTests(unittest.TestCase):
    def test_state_roundtrip_and_stop_time(self):
        for version in (2, 3):
            path = ROOT / "build" / f"fmi{version}-{fmpy.platform_tuple}" / "fmus" / "Dahlquist.fmu"
            description = read_model_description(path)
            with self.subTest(version=version), tempfile.TemporaryDirectory() as directory:
                extract(path, directory)
                fmu = instantiate_fmu(directory, description, fmi_type="CoSimulation")
                try:
                    if version == 2:
                        fmu.setupExperiment(startTime=0.0, stopTime=1.0)
                        fmu.enterInitializationMode()
                        get = fmu.getReal
                        get_state = fmu.getFMUstate
                        set_state = fmu.setFMUstate
                        free_state = fmu.freeFMUstate
                        serialize = fmu.serializeFMUstate
                        deserialize = fmu.deSerializeFMUstate
                    else:
                        fmu.enterInitializationMode(startTime=0.0, stopTime=1.0)
                        get = fmu.getFloat64
                        get_state = fmu.getFMUState
                        set_state = fmu.setFMUState
                        free_state = fmu.freeFMUState
                        serialize = fmu.serializeFMUState
                        deserialize = fmu.deserializeFMUState
                    fmu.exitInitializationMode()
                    fmu.doStep(currentCommunicationPoint=0.0, communicationStepSize=0.1)
                    state = get_state()
                    restored = deserialize(serialize(state))
                    fmu.doStep(currentCommunicationPoint=0.1, communicationStepSize=0.1)
                    expected = get([1])
                    set_state(restored)
                    fmu.doStep(currentCommunicationPoint=0.1, communicationStepSize=0.1)
                    self.assertEqual(get([1]), expected)

                    fmu.reset()
                    if version == 2:
                        fmu.setupExperiment(startTime=0.0)
                    else:
                        fmu.enterInitializationMode(startTime=0.0)
                    set_state(restored)
                    with self.assertRaises(FMICallException):
                        fmu.doStep(currentCommunicationPoint=0.1, communicationStepSize=1.0)
                    free_state(state)
                    free_state(restored)
                    self.assertFalse(state)
                    self.assertFalse(restored)
                finally:
                    fmu.freeInstance()
