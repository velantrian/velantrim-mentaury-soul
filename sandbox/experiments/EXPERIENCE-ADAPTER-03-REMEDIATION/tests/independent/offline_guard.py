"""Run an audit command under an inherited Linux filter that forbids networking."""
import ctypes
import errno
import os
import sys

lib = ctypes.CDLL('libseccomp.so.2')
lib.seccomp_init.argtypes = [ctypes.c_uint32]
lib.seccomp_init.restype = ctypes.c_void_p
lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
lib.seccomp_syscall_resolve_name.restype = ctypes.c_int
lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
lib.seccomp_load.argtypes = [ctypes.c_void_p]
ctx = lib.seccomp_init(0x7fff0000)
if not ctx:
    raise RuntimeError('seccomp_init failed')
for name in ('socket', 'socketpair', 'socketcall', 'connect', 'accept', 'accept4',
             'bind', 'listen', 'sendto', 'sendmsg', 'sendmmsg', 'io_uring_setup'):
    number = lib.seccomp_syscall_resolve_name(name.encode())
    if number >= 0 and lib.seccomp_rule_add(ctx, 0x00050000 | errno.EPERM, number, 0) != 0:
        raise RuntimeError(f'seccomp rule failed: {name}')
if lib.seccomp_load(ctx) != 0:
    raise RuntimeError('seccomp_load failed')
for key in ('DEEPSEEK_API_KEY', 'OBSLAB_DEEPSEEK_API_KEY', 'OPENAI_API_KEY'):
    os.environ.pop(key, None)
os.execvp(sys.argv[1], sys.argv[1:])
