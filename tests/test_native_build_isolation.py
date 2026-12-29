"""Builder contract tests; fake compiler is not native ABI qualification."""
import ast
import hashlib
import json
from pathlib import Path
import re
import shlex
import shutil
import tempfile
import unittest
from unittest.mock import Mock
import os

ROOT=Path(__file__).resolve().parents[1]


class IsolatedBuild(unittest.TestCase):
    def test_dependency_failure_identifies_the_command_when_pkg_config_has_empty_stderr(self):
        process=Mock();process.run.return_value=Mock(returncode=1,stdout='',stderr='')
        owner=dict(subprocess=process,shlex=shlex)
        tree=ast.parse((ROOT/'shared/native_build.py').read_text())
        node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='command')
        exec(compile(ast.Module(body=[node],type_ignores=[]),'native_build.py','exec'),owner)
        with self.assertRaises(RuntimeError) as failure:
            owner['command']('pkg-config','--variable=includedir','libcrypto')
        self.assertIn('exit 1',str(failure.exception))
        self.assertIn('pkg-config --variable=includedir libcrypto',str(failure.exception))
        self.assertIn('No diagnostic output',str(failure.exception))

    def test_time_header_change_and_forced_build_cannot_reuse_receipt_or_replace_installed_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(); include=root/'include'; include.mkdir()
            for name in ('vmod_abi.h','cache/cache_int.h','cache/cache.h','cache/cache_filter.h','vrt.h','vrt_obj.h','vtim.h',
                         'openssl/evp.h','openssl/opensslv.h'):
                path=include/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('SDK '+name)
            installed=root/'installed';installed.mkdir();(installed/'libvmod_cookie_handoff.so').write_bytes(b'old installed library')
            (installed/'cookie_handoff.build.json').write_text('old installed receipt')
            (root/'libcrypto.so').write_bytes(b'crypto dependency')
            output=root/'output';output.mkdir();compiles=[]
            def command(*args,cwd=None):
                if args[0]=='pkg-config':
                    return {'--variable=includedir':str(include.parent) if args[-1]=='varnishapi' else str(include),
                        '--variable=vmodtool':'tool','--variable=vmoddir':str(installed),
                        '--variable=libdir':str(root),'--modversion':'1.0','--cflags':'','--libs':'-lfake'}[args[1]]
                if args[0]=='cc':
                    compiles.append(args)
                    (Path(cwd)/'libvmod_cookie_handoff.so').write_bytes(b'compiled '+str(len(compiles)).encode())
                return ''
            # varnishapi's actual include convention is includedir/varnish.
            sdk=root/'varnish';shutil.move(include,sdk);include=sdk
            owner=dict(__file__=str(ROOT/'shared/native_build.py'),Path=Path,command=command,
                native_reuse_source=lambda include:None,hashlib=hashlib,json=json,re=re,shlex=shlex,
                fcntl=Mock(),tempfile=tempfile,os=os)
            tree=ast.parse((ROOT/'shared/native_build.py').read_text())
            node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='build')
            exec(compile(ast.Module(body=[node],type_ignores=[]),'native_build.py','exec'),owner)
            build=owner['build'];library=build(target=output)
            first=json.loads((output/'cookie_handoff.build.json').read_text())['signature']
            build(target=output);self.assertEqual(len(compiles),1)
            build(target=output,force=True);self.assertEqual(len(compiles),2)
            (include/'vtim.h').write_text('changed real SDK declaration')
            build(target=output);self.assertEqual(len(compiles),3)
            self.assertNotEqual(first,json.loads((output/'cookie_handoff.build.json').read_text())['signature'])
            self.assertEqual((installed/'libvmod_cookie_handoff.so').read_bytes(),b'old installed library')
            self.assertEqual((installed/'cookie_handoff.build.json').read_text(),'old installed receipt')
            self.assertEqual(library.parent,output)
            self.assertTrue(all('-Werror' in args for args in compiles))


if __name__=='__main__':unittest.main()
