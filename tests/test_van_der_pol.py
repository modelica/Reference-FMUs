from ctypes import c_double
from pathlib import Path

import fmpy
import pytest
from fmpy import extract, read_model_description
from fmpy.fmi2 import FMU2Model
from fmpy.fmi3 import FMU3Model


root = Path(__file__).parent.parent


@pytest.mark.parametrize('version', [2, 3])
def test_mu_derivative(version, platform, tmp_path):
    if version == 2 and platform.split('-')[0] not in {'x86', 'x86_64'}:
        pytest.skip(f"FMI 2 is not tested on {platform}")

    fmu_filename = root / 'build' / f'fmi{version}-{platform}' / 'install' / 'VanDerPol.fmu'
    model_description = read_model_description(fmu_filename)
    derivative = next(u for u in model_description.derivatives if u.variable.name == 'der(x1)')
    assert [v.name for v in derivative.dependencies] == ['x0', 'x1', 'mu']
    assert derivative.dependenciesKind == ['dependent', 'dependent', 'dependent']

    if platform != fmpy.platform_tuple:
        pytest.skip(f"Cannot load {platform} binaries on {fmpy.platform_tuple}")

    unzip_directory = extract(fmu_filename, unzipdir=tmp_path)
    fmu_class = FMU2Model if version == 2 else FMU3Model
    fmu = fmu_class(guid=model_description.guid, unzipDirectory=unzip_directory,
                    modelIdentifier=model_description.modelExchange.modelIdentifier, instanceName='test')
    fmu.instantiate()
    try:
        if version == 2:
            fmu.setupExperiment()
        fmu.enterInitializationMode()
        if version == 2:
            fmu.setReal([1, 3], [0.5, 2.0])
        else:
            fmu.setFloat64([1, 3], [0.5, 2.0])

        assert fmu.getDirectionalDerivative([4], [5], [2.0]) == pytest.approx([3.0])
        if version == 3:
            assert fmu.getAdjointDerivative([4], [5], [3.0]) == pytest.approx([4.5])

        fmu.exitInitializationMode()
        fmu.enterContinuousTimeMode()
        assert fmu.getDirectionalDerivative([4], [5], [2.0]) == pytest.approx([3.0])
        if version == 3:
            assert fmu.getAdjointDerivative([4], [5], [3.0]) == pytest.approx([4.5])

        fmu.setContinuousStates((c_double * 2)(1.0, 2.0), 2)
        assert fmu.getDirectionalDerivative([4], [5], [2.0]) == pytest.approx([0.0])
        if version == 3:
            assert fmu.getAdjointDerivative([4], [5], [3.0]) == pytest.approx([0.0])
        fmu.terminate()
    finally:
        fmu.freeInstance()
