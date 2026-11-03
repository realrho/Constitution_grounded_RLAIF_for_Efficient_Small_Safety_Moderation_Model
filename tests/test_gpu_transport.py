"""Exercise occupied ports, real HTTP readiness and narrow Teacher-record rebasing."""
import contextlib
import hashlib
import importlib.util
import io
import json
import socket
import sys
import tarfile
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    """Load one executable helper without invoking its command-line entry point."""
    spec = importlib.util.spec_from_file_location(name, ROOT/f'scripts/gpu/{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ports = load('check_server_ports')
readiness = load('wait_for_server')
imports = load('import_pilot_teacher')


class ServingTransportTest(unittest.TestCase):
    """A localhost HTTP fixture is sufficient to reproduce the nginx symptom."""

    def probe(self, body, status=200, model='expected-model', token='do-not-print-this-token'):
        """Serve one controlled response and return the readiness exit/output."""
        class Handler(BaseHTTPRequestHandler):
            """Return a synthetic response; suppress request/header logging."""

            def do_GET(self):
                """Answer the model-list request without evaluating a model."""
                self.send_response(status)
                if status == 302:
                    self.send_header('Location','http://127.0.0.1:1/never-follow')
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                """Keep headers and test secrets out of logs."""

        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            output = io.StringIO()
            argv=['wait','--base-url',f'http://127.0.0.1:{server.server_port}/v1',
                  '--model',model,'--pid','123','--timeout','2']
            try:
                with patch.object(sys,'argv',argv), patch.object(readiness.os,'kill'), \
                     patch.dict(readiness.os.environ,{'MODEL_API_KEY':token}), \
                     contextlib.redirect_stdout(output):
                    result=readiness.main()
            finally:
                server.shutdown()
                thread.join(timeout=2)
            self.assertNotIn('do-not-print-this-token',output.getvalue())
            return result,output.getvalue()

    def test_occupied_and_duplicate_ports_are_rejected(self):
        """Existing services remain alive; no bind-sharing flag hides a conflict."""
        with socket.socket() as occupied:
            occupied.bind(('127.0.0.1',0))
            occupied.listen()
            port=occupied.getsockname()[1]
            with self.assertRaisesRegex(OSError,'unavailable'):
                ports.check_ports([port])
            self.assertGreater(occupied.fileno(),-1)
        with self.assertRaisesRegex(ValueError,'distinct'):
            ports.check_ports([8000,8000])
        for invalid in [0,65536,-1]:
            with self.assertRaises(ValueError):
                ports.check_ports([invalid])

    def test_free_port_is_accepted(self):
        """A released ephemeral socket can be checked without starting a service."""
        with socket.socket() as available:
            available.bind(('127.0.0.1',0))
            port=available.getsockname()[1]
        ports.check_ports([port])

    def test_nginx_style_html_is_rejected_without_body(self):
        """HTTP 200 HTML reproduces the observed startup failure safely."""
        result,output=self.probe(b'<html>do-not-print-this-token</html>')
        self.assertEqual(result,1)
        self.assertIn('wrong serving endpoint',output)
        self.assertNotIn('<html>',output)

    def test_malformed_model_lists_fail(self):
        """Syntactically valid JSON still needs an actual model-list schema."""
        for value in [None,[],{}, {'data':[]},{'data':[{}]}, {'data':[{'id':4}]}]:
            with self.subTest(value=value):
                result,output=self.probe(json.dumps(value).encode())
                self.assertEqual(result,1)
                self.assertIn('wrong serving endpoint',output)

    def test_expected_model_is_required(self):
        """Readiness never accepts an unrelated server's listed model."""
        self.assertEqual(self.probe(b'{"data":[{"id":"expected-model"}]}')[0],0)
        result,output=self.probe(b'{"data":[{"id":"do-not-print-this-token"}]}')
        self.assertEqual(result,1)
        self.assertIn('different model',output)

    def test_auth_and_redirect_fail_without_disclosure(self):
        """Authorization failures stop; redirects never receive the local token."""
        for status in [401,403,302]:
            self.assertEqual(self.probe(b'do-not-print-this-token',status)[0],1)

    def test_dead_process_stops_before_http(self):
        """An exited serving process cannot be mistaken for another HTTP endpoint."""
        with patch.object(sys,'argv',['wait','--base-url','http://127.0.0.1:1/v1',
                                     '--model','x','--pid','123','--timeout','1']), \
             patch.object(readiness.os,'kill',side_effect=ProcessLookupError), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(readiness.main(),1)

    def test_invalid_credential_header_is_not_printed(self):
        """urllib can embed invalid header bytes in ValueError; never relay them."""
        result,output=self.probe(b'{}',token='do-not-print-this-token\ninvalid')
        self.assertEqual(result,1)
        self.assertIn('credential formatting',output)


class TeacherTransportImportTest(unittest.TestCase):
    """Transport migration never grants permission to change scientific settings."""

    def test_rebase_is_narrow_and_preserves_parent(self):
        """Only the bound URL and identity-file location may change."""
        parent={'teacher_config':{'model':'teacher','temperature':0,'server_identity_path':'old'},
                'student_config':{'model':'student','temperature':1,'base_url':'old-url'},'seed':17}
        teacher=dict(parent['teacher_config'],server_identity_path='new')
        student=dict(parent['student_config'],base_url='new-url')
        result=imports.rebase_lock(parent,teacher,student,'new','new-url')
        self.assertEqual(parent['teacher_config']['server_identity_path'],'old')
        self.assertEqual(result['seed'],17)
        for role,field,value in [('teacher','temperature',0.7),('student','model','other'),
                                 ('student','base_url','unapproved'),('teacher','api_key_env','OTHER')]:
            with self.subTest(role=role,field=field):
                changed_teacher,changed_student=dict(teacher),dict(student)
                (changed_teacher if role=='teacher' else changed_student)[field]=value
                with self.assertRaisesRegex(ValueError,'more than'):
                    imports.rebase_lock(parent,changed_teacher,changed_student,'new','new-url')

    def archive(self, members):
        """Write a synthetic regular-member TGZ and its externally supplied hash."""
        directory=Path(self.enterContext(tempfile.TemporaryDirectory()))
        path=directory/'parent.tgz'
        with tarfile.open(path,'w:gz') as archive:
            for name,data in members:
                info=tarfile.TarInfo(name); info.size=len(data)
                archive.addfile(info,io.BytesIO(data))
        return path,hashlib.sha256(path.read_bytes()).hexdigest()

    def test_exact_archive_and_manifest_are_required(self):
        """Changed members, missing members and an unapproved outer hash all fail."""
        payload=b'preserved teacher response'
        manifest=json.dumps({'files_sha256':{'record.json':hashlib.sha256(payload).hexdigest()}}).encode()
        path,sha=self.archive([('record.json',payload),('operator/B-evidence-manifest.json',manifest)])
        self.assertEqual(imports.read_archive(path,sha)['record.json'],payload)
        with self.assertRaisesRegex(ValueError,'authorization'):
            imports.read_archive(path,'0'*64)
        for members in [[('record.json',b'changed'),('operator/B-evidence-manifest.json',manifest)],
                        [('operator/B-evidence-manifest.json',manifest)]]:
            path,sha=self.archive(members)
            with self.assertRaises(ValueError):
                imports.read_archive(path,sha)

    def test_unsafe_and_duplicate_archive_names_are_refused(self):
        """No archive path can escape or overwrite another record."""
        for names in [['../escape'],['/absolute'],['record','record'],['C:/absolute']]:
            path,sha=self.archive([(name,b'{}') for name in names])
            with self.assertRaisesRegex(ValueError,'unsafe'):
                imports.read_archive(path,sha)


if __name__ == '__main__':
    unittest.main()
