import json
import logging
import threading
import uuid

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from urllib.parse import urlparse

from growbies.service.protocol.cmd import ServiceCmd, ServiceOp
from growbies.service.protocol.exc import ServiceCmdError
from growbies.service.service_queue import ServiceQueue, IDQueue

logger = logging.getLogger(__name__)

class RestListener:

    DEFAULT_HOST = '127.0.0.1'
    DEFAULT_PORT = 8080

    def __init__(self,
                 service_queue: ServiceQueue,
                 host: str = DEFAULT_HOST,
                 port: int = DEFAULT_PORT):

        self._service_queue = service_queue
        self._host = host
        self._port = port

        self._server = None
        self._thread = None

    def start(self):
        if self._server is not None:
            return

        self._server = ThreadingHTTPServer(
            (self._host, self._port),
            # Partially fill out the additionally parameters implemented by the child constructor.
            partial(RequestHandler, self)
        )

        self._server.daemon_threads = True

        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name='Growbies REST Listener',
            daemon=True
        )

        self._thread.start()

        logger.info(f'REST listener started on {self._host}:{self._port}.')

    def stop(self):
        if self._server is None:
            return

        logger.info('Stopping REST listener.')

        self._server.shutdown()
        self._server.server_close()

        if self._thread is not None:
            self._thread.join()

        self._server = None
        self._thread = None

        logger.info('REST listener stopped.')

    def execute(self, op: ServiceOp, kw: dict):
        qid = uuid.uuid4().hex

        with IDQueue(qid) as response_queue:
            cmd = ServiceCmd(
                op=op,
                kw=kw,
                qid=qid
            )

            self._service_queue.put(cmd)

            responses = list(
                response_queue.get_w_timeout(op.timeout_s)
            )

            if not responses:
                raise TimeoutError()

            response = responses[0]

            if isinstance(response, Exception):
                raise response

            return response

class RequestHandler(BaseHTTPRequestHandler):
    def __init__(self, listener: RestListener, *args, **kwargs):
        self._listener = listener
        super().__init__(*args, **kwargs)

    # noinspection method-overriding
    def log_message(self, fmt, *args):
        logger.info('REST: ' + fmt % args)

    def send_json(self, status: int, data):
        body = json.dumps(data).encode('utf-8')

        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_get(self):
        path = urlparse(self.path).path.rstrip('/')

        if path == '/api/v1/operations':
            operations = [
                {
                    'name': op.value,
                    'help': op.help,
                    'description': op.description,
                    'timeout_s': op.timeout_s
                }
                for op in ServiceOp.external()
            ]

            self.send_json(200, operations)
            return

        if path.startswith('/api/v1/operations/'):
            name = path.split('/')[-1]

            try:
                op = ServiceOp(name)
            except ValueError:
                self.send_json(404, {'error': 'Unknown operation.'})
                return

            if op not in ServiceOp.external():
                self.send_json(404, {'error': 'Unknown operation.'})
                return

            self.send_json(200, {
                'name': op.value,
                'help': op.help,
                'description': op.description,
                'timeout_s': op.timeout_s
            })
            return

        self.send_json(404, {'error': 'Not found.'})

    def do_post(self):
        path = urlparse(self.path).path.rstrip('/')
        prefix = '/api/v1/operations/'

        if not path.startswith(prefix):
            self.send_json(404, {'error': 'Not found.'})
            return

        name = path[len(prefix):]

        if not name or '/' in name:
            self.send_json(404, {'error': 'Not found.'})
            return

        try:
            op = ServiceOp(name)
        except ValueError:
            self.send_json(404, {'error': 'Unknown operation.'})
            return

        if op not in ServiceOp.external():
            self.send_json(404, {'error': 'Unknown operation.'})
            return

        try:
            content_length = int(self.headers.get('Content-Length', 0))

            if content_length <= 0 or content_length > 1024 * 1024:
                self.send_json(400, {'error': 'Invalid request size.'})
                return

            data = json.loads(self.rfile.read(content_length))

            if not isinstance(data, dict):
                self.send_json(400, {'error': 'Expected a JSON object.'})
                return

        except (ValueError, UnicodeDecodeError):
            self.send_json(400, {'error': 'Invalid JSON.'})
            return

        # noinspection broad-exception
        try:
            response = self._listener.execute(op, data)
        except TimeoutError:
            self.send_json(504, {'error': 'Service command timed out.'})
            return
        except ServiceCmdError as err:
            self.send_json(400, {'error': str(err)})
            return
        except Exception:
            logger.exception('REST command execution failed.')
            self.send_json(500, {'error': 'Internal server error.'})
            return

        if isinstance(response, Exception):
            self.send_json(400, {'error': str(response)})
        elif response is None:
            self.send_response(204)
            self.end_headers()
        else:
            self.send_json(200, response)

