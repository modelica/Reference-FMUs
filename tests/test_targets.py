import os
import subprocess
from pathlib import Path

import pytest

import fmpy
from fmpy import simulate_fmu
from fmpy.validation import validate_fmu


root = Path(__file__).parent.parent


def run_example(name):

    import platform

    example_args = [name]

    if platform.system() == 'Linux':

        result = subprocess.check_output(['file', name])

        if b'aarch64' in result:
            example_args = ['qemu-aarch64', '-L', '/usr/aarch64-linux-gnu'] + example_args

    subprocess.check_call(example_args, cwd=name.parent)


def validate(build_dir, model, fmi_types, simulate=True):

    fmu_filename = os.path.join(build_dir, 'install', model + '.fmu')

    problems = validate_fmu(fmu_filename)

    assert not problems

    if simulate:
        for fmi_type in fmi_types:
            simulate_fmu(fmu_filename, fmi_type=fmi_type)


def test_fmi2(arch, platform):

    if arch not in {'x86', 'x86_64'}:
        pytest.skip(f"{arch} not supported")

    build_dir = root / 'build' / f'fmi2-{platform}'

    models = ['BouncingBall', 'Dahlquist', 'Resource', 'Stair', 'VanDerPol', 'Feedthrough']

    for model in models:
        validate(build_dir, model=model, fmi_types=['ModelExchange', 'CoSimulation'],
                 simulate=platform == fmpy.platform_tuple)

    for model in models:
        for interface_type in ['cs', 'me']:
            run_example(build_dir / 'temp' / f'{model}_{interface_type}')


def test_fmi3(arch, platform):

    build_dir = root / 'build' / f'fmi3-{platform}'

    models = ['BouncingBall', 'Dahlquist', 'Feedthrough', 'Resource', 'Stair', 'StateSpace', 'VanDerPol']

    for model in models:
        validate(build_dir, model=model, fmi_types=['ModelExchange', 'CoSimulation'],
                 simulate=platform == fmpy.platform_tuple)

    for model in models:
        for interface_type in ['cs', 'me']:
            run_example(build_dir / 'temp' / f'{model}_{interface_type}')

    assert not validate_fmu(build_dir / 'install' / 'Clocks.fmu')


def test_cs_early_return(platform):
    run_example(root / 'build' / f'fmi3-{platform}' / 'temp' / 'cs_early_return')


def test_cs_event_mode(platform):
    run_example(root / 'build' / f'fmi3-{platform}' / 'temp' / 'cs_event_mode')


def test_cs_reconfiguration(platform):

    build_dir = root / 'build' / f'fmi3-{platform}' / 'temp'

    run_example(build_dir / 'cs_reconfiguration')

    with open(build_dir / 'cs_reconfiguration_out.csv') as f:
        file = f.read()

    assert file == '''time,y
0,0 1
0.1,0.1 1.1
0.2,0.2 1.2
0.3,0.3 1.3
0.4,0.4 1.4
0.5,0.5 1.5
0.6,0.6 1.6 2.6
0.7,0.7 1.7 2.7
0.8,0.8 1.8 2.8
0.9,0.9 1.9 2.9
1,1 2 3
'''


@pytest.mark.parametrize('fmi_type', ['CoSimulation', 'ModelExchange'])
@pytest.mark.parametrize('before_init', [True, False])
def test_state_space_initial_state(platform, fmi_type, before_init):

    if platform != fmpy.platform_tuple:
        pytest.skip('Cannot load a non-native FMU')

    directory = str(root / 'build' / f'fmi3-{platform}' / 'temp' / 'StateSpace')
    md = fmpy.read_model_description(directory)
    vr = {v.name: v.valueReference for v in md.modelVariables}
    fmu = fmpy.instantiate_fmu(directory, md, fmi_type=fmi_type)

    try:
        x0 = [1.0, -2.0, 3.0]
        fmu.setFloat64([vr['u']], [0.0] * 3)

        if before_init:
            fmu.setFloat64([vr['x0']], x0)
        fmu.enterInitializationMode()
        if not before_init:
            fmu.setFloat64([vr['x0']], x0)
        fmu.exitInitializationMode()

        assert fmu.getFloat64([vr['y']], 3) == x0
        assert fmu.getFloat64([vr['x']], 3) == x0

        fmu.reset()
        assert fmu.getFloat64([vr['x0']], 3) == [0.0] * 3
    finally:
        fmu.freeInstance()
