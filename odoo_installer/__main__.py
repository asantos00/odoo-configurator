"""Owner-friendly commands; standard-library only."""

import argparse
import json
import signal
import sys
from datetime import datetime
from pathlib import Path

from . import __version__
from .handoff import write_handoff
from .lab import LabError, run_lab
from .research import HOSTING, locate
from .spec import VERSIONS, load, preview, validate


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python3 -m odoo_installer', description=__doc__)
    parser.add_argument('--version', action='version', version=__version__)
    sub = parser.add_subparsers(dest='command', required=True)
    for cmd, help_text in [('validate', 'Check the plan locally, without Docker'),
                           ('plan', 'Print a deterministic offline change preview'),
                           ('verify', 'Apply twice and verify in a disposable local Docker network')]:
        command = sub.add_parser(cmd, help=help_text)
        command.add_argument('blueprint', type=Path)
        if cmd == 'verify':
            command.add_argument('--out', type=Path, help='New directory for report.json and logs')
            command.add_argument('--pull', action='store_true', help='Download official versioned images before the run')
            command.add_argument('--major', type=int, choices=sorted(VERSIONS), help='Explicitly retarget this sandbox run to another supported major')
    handoff = sub.add_parser('handoff', help='Write a business-readable Markdown handoff from a verified lab report')
    handoff.add_argument('blueprint', type=Path)
    handoff.add_argument('report', type=Path)
    handoff.add_argument('--out', type=Path, required=True)
    handoff.add_argument('--major', type=int, choices=sorted(VERSIONS), help='Use the same explicit major override as the verification run')
    research = sub.add_parser('research', help='Find versioned source routes without making network calls')
    research.add_argument('topic', help='Generic Odoo workflow or connector question; omit business identifiers')
    research.add_argument('--major', type=int, choices=sorted(VERSIONS), required=True)
    research.add_argument('--hosting', choices=HOSTING, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'research':
            print(json.dumps(locate(args.topic, args.major, args.hosting), indent=2, ensure_ascii=False))
            return 0
        plan = load(args.blueprint)
        if getattr(args, 'major', None) is not None:
            plan['target']['major'] = args.major
            validate(plan)
        if args.command == 'validate':
            print('Valid disposable factory blueprint. No changes were made.')
        elif args.command == 'plan':
            print(json.dumps(preview(plan), indent=2, ensure_ascii=False))
        elif args.command == 'handoff':
            write_handoff(args.out, plan, json.loads(args.report.read_text(encoding='utf-8')))
            print(f'Wrote sandbox handoff: {args.out}')
        else:
            out = args.out or Path('.artifacts') / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
            report = run_lab(plan, out, pull=args.pull)
            records = report['stages'].get('verify', {}).get('workflow', {})
            print(f'{report["status"].upper()}: {out / "report.json"}')
            if report['status'] != 'pass':
                for name in ('error', 'teardown_error'):
                    if name in report:
                        print(report[name], file=sys.stderr)
                return 1
            print(f'{report["odoo_image"]} · made {records["produced"]}, shipped {records["shipped"]}, '
                  f'remaining {records["remaining"]} · {len(report["controls"])} rejection controls · lab removed')
    except (OSError, ValueError, LabError) as error:
        print(f'Installer stopped: {error}', file=sys.stderr)
        return 2
    return 0


def interrupt(signum, frame):
    # Let the current runner's finally block tear down its own project on a polite cancel.
    raise KeyboardInterrupt


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, interrupt)
    if hasattr(signal, 'SIGHUP'):
        signal.signal(signal.SIGHUP, interrupt)
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('Installer interrupted; check its report for teardown.', file=sys.stderr)
        sys.exit(130)
