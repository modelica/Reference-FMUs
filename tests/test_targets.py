import os
import subprocess
from pathlib import Path

import pytest

import fmpy
from fmpy import extract, read_model_description, simulate_fmu
from fmpy.fmi3 import FMU3Slave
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


def test_cs_event_mode_reports_one_bounce(platform, tmp_path):
    if platform != fmpy.platform_tuple:
        pytest.skip("BouncingBall requires a native FMU binary")

    fmu_filename = root / 'build' / f'fmi3-{platform}' / 'install' / 'BouncingBall.fmu'
    md = read_model_description(fmu_filename)
    extract(fmu_filename, tmp_path)
    fmu = FMU3Slave(guid=md.guid, unzipDirectory=str(tmp_path),
                   modelIdentifier=md.coSimulation.modelIdentifier, instanceName='BouncingBall')
    fmu.instantiate(eventModeUsed=True, earlyReturnAllowed=True)

    def finish_event():
        while True:
            update_needed, terminate, *_ = fmu.updateDiscreteStates()
            assert not terminate
            if not update_needed:
                break
        fmu.enterStepMode()

    event_times = []
    try:
        fmu.enterInitializationMode(startTime=0)
        fmu.exitInitializationMode()
        finish_event()

        for i in range(500):
            event, terminate, _, time = fmu.doStep(
                currentCommunicationPoint=i * 0.001, communicationStepSize=0.001)
            assert not terminate
            if event:
                event_times.append(time)
                fmu.enterEventMode()
                finish_event()

        fmu.terminate()
    finally:
        fmu.freeInstance()

    assert event_times == pytest.approx([0.453])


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
