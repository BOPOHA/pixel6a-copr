#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Read the desktop account settings and start its commands."""
import argparse
import configparser
import os
from pathlib import Path
import pwd
import re
import sys

CONFIG = Path('/etc/pixel6a/session.conf')


def identity(path=CONFIG):
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(Path(path).read_text())
    if config.sections() != ['Session'] or set(config['Session']) != {'user', 'uid'}:
        raise ValueError('The session configuration must contain User and UID.')
    user = config['Session']['User']
    uid = config['Session']['UID']
    if not re.fullmatch(r'[a-z_][a-z0-9_-]{0,31}', user) or user == 'root':
        raise ValueError('The session user name is invalid.')
    if not re.fullmatch(r'[0-9]+', uid) or not 1000 <= int(uid) <= 65535:
        raise ValueError('The session UID must be from 1000 to 65535.')
    return user, int(uid)


def environment(path=CONFIG):
    user, uid = identity(path)
    runtime = f'/run/user/{uid}'
    return {
        'PIXEL6A_SESSION_USER': user,
        'PIXEL6A_SESSION_UID': str(uid),
        'XDG_RUNTIME_DIR': runtime,
        'DBUS_SESSION_BUS_ADDRESS': f'unix:path={runtime}/bus',
        'WAYLAND_DISPLAY': 'wayland-0',
        'PULSE_SERVER': f'unix:{runtime}/pulse/native',
    }


def user_command(*command, path=CONFIG):
    user, uid = identity(path)
    if pwd.getpwnam(user).pw_uid != uid:
        raise ValueError('The session account UID does not match session.conf.')
    variables = [f'{name}={value}' for name, value in environment(path).items()]
    if os.geteuid() == 0:
        return ['runuser', '-u', user, '--', 'env', *variables, *command]
    if os.geteuid() != uid:
        raise ValueError('Run this command as root or the session user.')
    return ['env', *variables, *command]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=CONFIG)
    parser.add_argument('action', choices=('identity', 'environment', 'run'))
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        if args.action == 'identity':
            print(*identity(args.config))
        elif args.action == 'environment':
            for name, value in environment(args.config).items():
                print(f'{name}={value}')
        elif args.command:
            command = user_command(*args.command, path=args.config)
            os.execvp(command[0], command)
        else:
            parser.error('Supply a command after run.')
    except (OSError, ValueError, KeyError, configparser.Error) as error:
        sys.exit(str(error))


if __name__ == '__main__':
    main()
