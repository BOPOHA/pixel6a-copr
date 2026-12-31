#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the actual manager token helper with the GLib library."""
from pathlib import Path
import subprocess
import tempfile

source = Path('src/mm-base-manager.c').read_text()
start = source.index('static void\nrenew_authorization_cancellable (')
end = source.index('\nvoid\nmm_base_manager_start', start)
helper = source[start:end]
for name, next_marker in (('mm_base_manager_start', '/*****************************************************************************/'),
                          ('mm_base_manager_sync', '#endif')):
    begin = source.index('\n' + name + ' (')
    finish = source.index(next_marker, begin)
    body = source[begin:finish]
    assert body.count('renew_authorization_cancellable (self);') == 1
    assert body.index('g_return_if_fail (MM_IS_BASE_MANAGER (self));') < body.index('renew_authorization_cancellable (self);')
assert 'g_cancellable_cancel (self->priv->authp_cancellable);' in source
prefix = r'''
#include <assert.h>
#include <gio/gio.h>
#include <stdio.h>
typedef struct { GCancellable *authp_cancellable; } Private;
typedef struct { Private *priv; } MMBaseManager;
'''
checks = r'''
int main(void) {
    Private priv = { g_cancellable_new() };
    MMBaseManager self = { &priv };
    GCancellable *initial = priv.authp_cancellable;
    renew_authorization_cancellable(&self);
    assert(priv.authp_cancellable == initial);
    for (int i = 0; i < 600; i++) {
        GCancellable *pending = g_object_ref(priv.authp_cancellable);
        g_cancellable_cancel(pending);
        assert(g_cancellable_is_cancelled(pending));
        renew_authorization_cancellable(&self);
        assert(priv.authp_cancellable != pending);
        assert(!g_cancellable_is_cancelled(priv.authp_cancellable));
        assert(g_cancellable_is_cancelled(pending));
        GCancellable *current = priv.authp_cancellable;
        renew_authorization_cancellable(&self);
        assert(priv.authp_cancellable == current);
        assert(g_cancellable_is_cancelled(pending));
        g_object_unref(pending);
    }
    g_object_unref(priv.authp_cancellable);
    puts("Authorization token checks passed: 600 cleanup and resume cycles.");
    return 0;
}
'''
with tempfile.TemporaryDirectory() as directory:
    program = Path(directory) / 'auth.c'
    binary = Path(directory) / 'auth'
    program.write_text(prefix + helper + checks)
    flags = subprocess.check_output(['pkg-config', '--cflags', '--libs', 'gio-2.0'], text=True).split()
    subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', str(program), *flags, '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
