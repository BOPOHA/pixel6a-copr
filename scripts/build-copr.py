#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Build the current COPR packages in dependency batches."""
from pathlib import Path
import json
import re
import subprocess
import sys

project, chroot, copr = sys.argv[1:]
repo = Path(__file__).resolve().parent.parent
packages = {p.stem for p in (repo / 'drivers').glob('*/*.spec')}
chain = {'kernel-pixel6a', 'pixel6a-trusty', 'pixel6a-gsa', 'pixel6a-aoc'}
groups = [
    (['kernel-pixel6a'], None),
    (['pixel6a-trusty'], 'kernel-pixel6a'),
    (['pixel6a-gsa'], 'pixel6a-trusty'),
    (['pixel6a-aoc'], 'pixel6a-gsa'),
    (sorted(packages - chain), 'kernel-pixel6a'),
]
assert {name for batch, _ in groups for name in batch} == packages
builds = {}
for batch, dependency in groups:
    first = None
    for name in batch:
        command = [copr, 'build-package', project, '--name', name,
                   '-r', chroot, '--nowait']
        if first is not None:
            command += ['--with-build-id', str(first)]
        elif dependency is not None:
            command += ['--after-build-id', str(builds[dependency])]
        result = subprocess.run(command, text=True, capture_output=True)
        print(result.stdout, end='', flush=True)
        print(result.stderr, end='', file=sys.stderr, flush=True)
        result.check_returncode()
        match = re.search(r'/coprs/build/(\d+)/?', result.stdout)
        if not match:
            raise SystemExit('The COPR response has no build ID.')
        build_id = int(match[1])
        builds[name] = build_id
        if first is None:
            first = build_id
out = repo / 'build'
out.mkdir(exist_ok=True)
(out / 'copr-builds.json').write_text(json.dumps(builds, indent=2) + '\n')
subprocess.run([copr, 'watch-build', *map(str, builds.values())], check=True)
result = subprocess.check_output(
    [copr, 'list-builds', project, '--output-format', 'json'], text=True)
states = {b['id']: b['state'] for b in json.loads(result)}
failed = {name: states.get(build_id, 'unknown')
          for name, build_id in builds.items()
          if states.get(build_id) != 'succeeded'}
if failed:
    raise SystemExit('COPR builds failed: ' + json.dumps(failed, sort_keys=True))
print(f'All {len(builds)} COPR builds passed.', flush=True)
