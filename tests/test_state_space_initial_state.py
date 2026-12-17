from pathlib import Path
from tempfile import TemporaryDirectory

import fmpy
import numpy as np
import pytest

from fmpy import extract, read_model_description
from fmpy.fmi3 import FMU3Model, FMU3Slave


@pytest.mark.parametrize('fmi_type', ['ModelExchange', 'CoSimulation'])
@pytest.mark.parametrize('set_in_initialization', [False, True])
def test_state_space_initial_state(platform, fmi_type, set_in_initialization):
    if platform != fmpy.platform_tuple:
        pytest.skip('Native FMU binary is required')
    filename = Path(__file__).parent.parent / 'build' / f'fmi3-{platform}' / 'install' / 'StateSpace.fmu'
    description = read_model_description(filename)
    with TemporaryDirectory() as directory:
        extract(filename, unzipdir=directory)
        cls = FMU3Model if fmi_type == 'ModelExchange' else FMU3Slave
        fmu = cls(guid=description.guid, unzipDirectory=directory, modelIdentifier='StateSpace')
        fmu.instantiate()
        try:
            if set_in_initialization:
                fmu.enterInitializationMode()
            fmu.setFloat64([8], [2, -3, 4])
            if not set_in_initialization:
                fmu.enterInitializationMode()
            fmu.setFloat64([9], [0, 0, 0])
            fmu.exitInitializationMode()
            np.testing.assert_array_equal(fmu.getFloat64([11], 3), [2, -3, 4])
            np.testing.assert_array_equal(fmu.getFloat64([10], 3), [2, -3, 4])
            fmu.setFloat64([8], [5, 6, 7])
            np.testing.assert_array_equal(fmu.getFloat64([11], 3), [2, -3, 4])
        finally:
            fmu.freeInstance()
