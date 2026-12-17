from pathlib import Path
from zipfile import ZipFile

import fmpy
import numpy as np
import pytest

from fmpy import read_model_description, simulate_fmu


def test_state_space_default_matrix(platform):
    if platform != fmpy.platform_tuple:
        pytest.skip('Native FMU binary is required')
    root = Path(__file__).parent.parent
    filename = root / 'build' / f'fmi3-{platform}' / 'install' / 'StateSpace.fmu'
    description = read_model_description(filename)
    a = next(variable for variable in description.modelVariables if variable.name == 'A')
    np.testing.assert_array_equal(np.array(a.start.split(), dtype=float), [-1, 0, 0, 0, -1, 0, 0, 0, -1])

    result = simulate_fmu(filename, fmi_type='CoSimulation', output_interval=1, output=['y'])
    with ZipFile(filename) as archive:
        packaged = archive.read('extra/org.fmi-standard.fmi-ls-ref/StateSpace_out.csv')
    assert packaged == (root / 'StateSpace' / 'StateSpace_out.csv').read_bytes()
    with (root / 'StateSpace' / 'StateSpace_out.csv').open() as file:
        next(file)
        expected = np.array([[float(value) for value in line.replace(',', ' ').split()] for line in file])
    np.testing.assert_array_equal(result['time'], expected[:, 0])
    np.testing.assert_allclose(result['y'], expected[:, 1:], rtol=1e-12, atol=1e-12)
