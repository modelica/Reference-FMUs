from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import fmpy
import numpy as np
import pytest

from fmpy import extract, read_model_description
from fmpy.fmi3 import FMU3Model, FMU3Slave


@contextmanager
def state_space(platform, fmi_type):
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
            yield fmu
        finally:
            fmu.freeInstance()


@pytest.mark.parametrize('m,n,r', [(2, 3, 4), (5, 1, 3), (1, 5, 2)])
@pytest.mark.parametrize('fmi_type', ['ModelExchange', 'CoSimulation'])
def test_state_space_nonsquare_matrices(platform, m, n, r, fmi_type):
    with state_space(platform, fmi_type) as fmu:
        fmu.enterConfigurationMode()
        fmu.setUInt64([1, 2, 3], [m, n, r])
        fmu.exitConfigurationMode()
        a = np.arange(1., n * n + 1).reshape(n, n)
        b = np.arange(1., n * m + 1).reshape(n, m)
        c = np.arange(1., r * n + 1).reshape(r, n)
        d = np.arange(1., r * m + 1).reshape(r, m)
        x = np.arange(2., n + 2)
        u = np.arange(5., m + 5)
        for vr, matrix in ((4, a), (5, b), (6, c), (7, d)):
            fmu.setFloat64([vr], matrix.ravel().tolist())
            np.testing.assert_array_equal(fmu.getFloat64([vr], matrix.size), matrix.ravel())
        fmu.setFloat64([11], x.tolist())
        fmu.setFloat64([9], u.tolist())
        fmu.enterInitializationMode()
        fmu.exitInitializationMode()
        np.testing.assert_array_equal(fmu.getFloat64([12], n), a @ x + b @ u)
        np.testing.assert_array_equal(fmu.getFloat64([10], r), c @ x + d @ u)
        for vr, matrix, vector, unknown in ((4, a, x, 12), (5, b, u, 12),
                                            (6, c, x, 10), (7, d, u, 10)):
            seed = np.arange(1., matrix.size + 1).reshape(matrix.shape)
            actual = fmu.getDirectionalDerivative([unknown], [vr], seed.ravel().tolist(), matrix.shape[0])
            np.testing.assert_array_equal(actual, seed @ vector)
