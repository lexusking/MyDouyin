#!/usr/bin/env python3
"""Offline build routing regression tests: no SDK/downloads required."""
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class Api21BuildTest(unittest.TestCase):
    def test_api21_routes_to_isolated_gradle_output(self):
        self.check_routing('--api21', 21, skip_core=True)

    def test_api22_routing_is_unchanged(self):
        self.check_routing('--api22', 22, skip_core=True)

    def test_api21_native_builds_are_isolated(self):
        self.check_routing('--api21', 21, skip_core=False)

    def check_routing(self, flag, api, skip_core):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'scripts').mkdir()
            (root / f'tv/android/app/build/api{api}/outputs/apk/debug').mkdir(parents=True)
            script = root / 'scripts/build-android-tv.sh'
            script.write_text((ROOT / 'scripts/build-android-tv.sh').read_text())
            apk = root / f'tv/android/app/build/api{api}/outputs/apk/debug/app-universal-debug.apk'
            import zipfile
            with zipfile.ZipFile(apk, 'w') as out:
                out.writestr('lib/armeabi-v7a/libmydouyin_core.so', 'fixture')
            gradle = root / 'tv/android/gradlew'
            gradle.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
            gradle.chmod(0o755)
            (root / 'jdk/bin').mkdir(parents=True)
            java = root / 'jdk/bin/java'
            java.touch()
            java.chmod(0o755)
            (root / 'sdk/platforms').mkdir(parents=True)
            for name in ('core', 'audio'):
                native = root / f'scripts/build-android-tv-{name}.sh'
                native.write_text('#!/bin/bash\nset -eu\n[[ "$ANDROID_API" == "' + str(api) + '" ]]\nout=""\nwhile [[ $# -gt 0 ]]; do\n case "$1" in --out) out="$2"; shift 2;; *) shift;; esac\ndone\n[[ "$out" == *"api' + str(api) + '"* ]] || { echo "native output not isolated" >&2; exit 1; }\nfor abi in arm64-v8a armeabi-v7a x86_64; do\n mkdir -p "$out/$abi"\n touch "$out/$abi/libmydouyin_' + name + '.so"\ndone\n')
                native.chmod(0o755)
            import os
            result = subprocess.run(['bash', str(script), flag, *(['--skip-core'] if skip_core else []), '--version', '0.4.23'],
                                    env={**os.environ, 'JAVA_HOME': str(root / 'jdk'), 'ANDROID_HOME': str(root / 'sdk')},
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn(f'-Papi{api}=true', result.stdout)
            self.assertNotIn(f'-Papi{22 if api == 21 else 21}=true', result.stdout)

    def test_api21_and_api22_are_mutually_exclusive(self):
        result = subprocess.run(['bash', str(ROOT / 'scripts/build-android-tv.sh'), '--api21', '--api22'], text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('mutually exclusive', result.stderr)


if __name__ == '__main__':
    unittest.main()
