"""Disposable Compose runner. The manifest never selects a URL, daemon, or shell command."""

import base64
import json
import os
import subprocess
import uuid
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

from .spec import MODULES, canonical, digest

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(__file__).with_name('runtime')
RESULT = 'INSTALLER_RESULT='
DB = 'odoo_installer_lab'


class LabError(RuntimeError):
    pass


def docker_prefix():
    if os.environ.get('DOCKER_HOST'):
        raise LabError('Unset DOCKER_HOST and select an explicit local Docker context')
    try:
        context = subprocess.run(['docker', 'context', 'show'], text=True, capture_output=True, check=True, timeout=10).stdout.strip()
        prefix = ['docker', '--context', context]
        address = subprocess.run(prefix + ['context', 'inspect', context, '--format', '{{.Endpoints.docker.Host}}'],
                                 text=True, capture_output=True, check=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError) as error:
        raise LabError(f'Cannot inspect Docker context: {error}') from error
    if not address.startswith(('unix:///', 'npipe:////./pipe/')):
        raise LabError('Only a local Unix socket or local Windows named pipe is supported; remote/TCP Docker refused')
    return prefix


def script(plan, phase):
    encoded = base64.b64encode(canonical(plan).encode()).decode()
    prefix = f'import base64, json\nPLAN=json.loads(base64.b64decode({encoded!r}))\nPLAN_DIGEST={digest(plan)!r}\nMODE={phase!r}\n'
    filename = 'apply.py' if phase == 'apply' else 'verify.py'
    return prefix + (RUNTIME / 'common.py').read_text(encoding='utf-8') + '\n' + (RUNTIME / filename).read_text(encoding='utf-8')


def check_compose(config, project, image):
    """Reject non-isolated Compose output before starting, not just in documentation."""
    def isolated(condition, message):
        if not condition:
            raise LabError(f'Compose isolation check: {message}')

    services = config.get('services', {})
    networks = config.get('networks', {})
    volumes = config.get('volumes', {})
    isolated(set(services) == {'db', 'runner'}, 'unexpected services')
    isolated(set(networks) == {'lab'} and networks['lab'].get('name') == f'{project}_lab'
             and networks['lab'].get('internal') is True and not networks['lab'].get('external'), 'network is not private and namespaced')
    isolated(set(volumes) == {'db-data', 'odoo-data'} and all(
        val.get('name') == f'{project}_{key}' and not (val.get('external') or val.get('driver_opts'))
        for key, val in volumes.items()), 'storage is not private and namespaced')
    for key, service in services.items():
        isolated(not any(service.get(field) for field in ('ports', 'privileged', 'network_mode', 'pid', 'ipc',
                 'cap_add', 'devices', 'secrets', 'configs', 'volumes_from', 'build', 'entrypoint', 'command',
                 'external_links', 'extra_hosts', 'dns', 'use_api_socket')), f'{key}: non-lab capabilities')
        isolated(set(service.get('networks', {})) == {'lab'}, f'{key}: invalid network membership')
        expected = ('db-data', '/var/lib/postgresql/data') if key == 'db' else ('odoo-data', '/var/lib/odoo')
        mounts = service.get('volumes', [])
        isolated(len(mounts) == 1 and mounts[0].get('type') == 'volume'
                 and (mounts[0].get('source'), mounts[0].get('target')) == expected, f'{key}: invalid mount')
    isolated(services['db'].get('image') == 'postgres:16' and services['runner'].get('image') == image, 'unexpected images')
    isolated(services['db'].get('environment') == {'POSTGRES_DB': 'postgres', 'POSTGRES_USER': 'odoo',
                                                   'POSTGRES_PASSWORD': 'local-lab-only'}, 'unexpected database environment')
    isolated(services['runner'].get('environment') == {'HOST': 'db', 'PORT': '5432', 'USER': 'odoo',
                                                       'PASSWORD': 'local-lab-only'}, 'unexpected runner environment')


def run_lab(plan, out, *, controls=True, pull=False):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False, mode=0o700)
    project = f'odoi-{uuid.uuid4().hex}'
    image = f'odoo:{plan["target"]["major"]}.0'
    report = {'status': 'fail', 'started_at': datetime.now(timezone.utc).isoformat(), 'project': project,
              'target': plan['target'], 'odoo_image': image, 'plan_sha256': digest(plan), 'stages': {},
              'controls': {}, 'teardown': False}
    child_env = dict(os.environ, LAB_ODOO_IMAGE=image)
    compose = None
    lab_started = False

    def command(name, argv, *, payload=None, timeout=240, expected_error=None, separate_stderr=False):
        log = out / f'{name}.log'
        try:
            with ExitStack() as stack:
                stdout = stack.enter_context(log.open('x', encoding='utf-8'))
                stderr = (stack.enter_context((out / f'{name}.stderr.log').open('x', encoding='utf-8'))
                          if separate_stderr else subprocess.STDOUT)
                result = subprocess.run(argv, input=payload, stdout=stdout, stderr=stderr,
                                        text=True, env=child_env, timeout=timeout, cwd=ROOT, check=False)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise LabError(f'{name} failed: {error}; see {log}') from error
        content = log.read_text(encoding='utf-8', errors='replace')
        if expected_error is not None:
            if result.returncode == 0 or f'RuntimeError: {expected_error}' not in content:
                raise LabError(f'{name}: independent verifier did not reject the intended state; see {log}')
        elif result.returncode:
            raise LabError(f'{name} exited {result.returncode}; see {log}')
        return content

    def shell(name, phase, expected_error=None):
        text = command(name, compose + ['run', '--rm', '--no-deps', '-T', 'runner', 'odoo', 'shell', *options],
                       payload=script(plan, phase), expected_error=expected_error)
        if expected_error:
            return {'status': 'rejected', 'expected': expected_error, 'log': f'{name}.log'}
        records = [line[len(RESULT):] for line in text.splitlines() if line.startswith(RESULT)]
        if len(records) != 1:
            raise LabError(f'{name}: expected exactly one structured result; see {out}/{name}.log')
        return json.loads(records[0])

    try:
        docker = docker_prefix()
        compose = docker + ['compose', '--env-file', os.devnull, '-f', str(ROOT / 'compose.yaml'), '--project-name', project]
        options = ['-d', DB, '--no-http', '--no-database-list', '--max-cron-threads=0', '--log-level=warn']
        rendered = command('compose', compose + ['config', '--format', 'json'], separate_stderr=True)
        check_compose(json.loads(rendered), project, image)
        report['isolation_checked'] = True
        if pull:
            command('pull', compose + ['pull'], timeout=1200)
        # Fail before creating any resources if either image is unavailable. Starts may not pull implicitly.
        for name, tag in [('odoo', image), ('postgres', 'postgres:16')]:
            inspect = command(f'{name}-image', docker + ['image', 'inspect', '--format', '{{.Id}} {{.Architecture}}', tag])
            report[f'{name}_image_identity'] = inspect.strip()
        lab_started = True
        command('db', compose + ['up', '-d', '--pull', 'never', '--wait', '--wait-timeout', '55', 'db'], timeout=65)
        command('initialize', compose + ['run', '--rm', '--no-deps', '-T', 'runner', 'odoo', *options,
                                        '--without-demo=True', '--stop-after-init', '-i', ','.join(MODULES)], timeout=360)
        if controls:
            report['controls']['no_apply'] = shell('no-apply', 'verify', 'missing or stale plan marker')
        report['stages']['create'] = shell('apply', 'apply')
        if report['stages']['create'].get('effect') != 'created':
            raise LabError('Fresh project did not create its configuration')
        report['stages']['replay'] = shell('replay', 'apply')
        if report['stages']['replay'].get('effect') != 'unchanged':
            raise LabError('Second apply was not a no-op')
        report['stages']['verify'] = shell('verify', 'verify')
        if report['stages']['verify'].get('stage') != 'verified':
            raise LabError('Verifier did not produce workflow proof')
        if controls:
            for mode, expected in [('mutant-fefo', 'FEFO strategy missing'), ('mutant-bom', 'BoM components mismatch'),
                                   ('mutant-hold', 'warehouse route mismatch')]:
                report['controls'][mode] = shell(mode, mode, expected)
            # Re-read after the uncommitted mutations. This proves the control processes did not leak state.
            report['stages']['after_controls'] = shell('after-controls', 'verify')
        report['status'] = 'pass'
    except (LabError, ValueError, KeyError) as error:
        report['error'] = str(error)
    except KeyboardInterrupt:
        report['status'] = 'fail'
        report['error'] = 'Interrupted; tearing down the disposable project'
        raise
    finally:
        if lab_started:
            try:
                command('teardown', compose + ['down', '--volumes', '--remove-orphans'], timeout=45)
                remaining = command('teardown-check', docker + ['ps', '-aq', '--filter', f'label=com.docker.compose.project={project}'])
                volumes = command('teardown-volumes', docker + ['volume', 'ls', '-q', '--filter', f'label=com.docker.compose.project={project}'])
                networks = command('teardown-networks', docker + ['network', 'ls', '-q', '--filter', f'label=com.docker.compose.project={project}'])
                if any(x.strip() for x in (remaining, volumes, networks)):
                    raise LabError('Disposable Docker resources remain after teardown')
                report['teardown'] = True
            except LabError as error:
                report['status'] = 'fail'
                report['teardown_error'] = str(error)
        (out / 'report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return report
