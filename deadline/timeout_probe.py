"""Loopback protocol fixtures for model verify. No inference or external endpoints."""
import json, os, socketserver, threading, time, sys
from uuid import uuid4
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch
from opendirector import cli

def check(live, scenario):
    project, deployment, config, asset, operation = [str(uuid4()) for _ in range(5)]
    recipe = dict(id='qwen3-asr-0.6b-cuda', engine='vllm-omni', capabilities=['asr'])
    model = 'Qwen/Qwen3-ASR-0.6B'
    inventory = dict(deployments=[dict(id=deployment, state='ready', recipeId=recipe['id'], configId=config)],
                     models=[dict(modelId=model, recipes=[recipe])])
    task = dict(id=operation, projectId=project, tool='audio-transcribe', status='queued', placement='pending',
                sourceAssetIds=[asset], sourceFingerprint='source', modelConfigIds={'audio.transcribe': config},
                modelSnapshots={'audio.transcribe': {'modelId': model}}, outputs=[])
    actions = []
    stop = threading.Event()
    started = []
    def getdata(action):
        actions.append(action)
        if action == 'inventory':
            return inventory
        if action == 'submit':
            started.append(time.monotonic())
            return task
        if action == 'get':
            if scenario == 'sleep' and actions.count('get') == 1:
                time.sleep(.17)
                return {**task, 'status':'running'}
            if scenario in ('error', 'offline', 'cleanup'):
                return None
            if scenario != 'trickle':
                stop.wait(1.2)
            return {**task, 'status':'failed'}
        raise AssertionError(action)
    def send(w, data, slow):
        try:
            if slow:
                for i in range(0,4):
                    w.write(data[i:i+1])
                    w.flush()
                    if stop.wait(.21):
                        return
                data=data[4:]
            w.write(data)
        except OSError:
            pass
    class HTTP(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_GET(self):
            a = 'inventory' if self.path.endswith('/inventory') else 'get'
            self.reply(getdata(a), a=='get' and scenario=='trickle')
        def do_POST(self):
            data = self.rfile.read(int(self.headers.get('Content-Length', 0)))
            if self.path.endswith('/open'):
                self.reply({})
            else:
                assert json.loads(data)['id']==operation
                self.reply(getdata('submit'))
        def do_DELETE(self):
            actions.append('release')
            assert self.path == '/api/creation/sessions/' + self.headers['X-OpenDirector-Session']
            if scenario == 'cleanup':
                stop.wait(1.2)
            self.reply(None if scenario == 'offline' else {})
        def reply(self, value, slow=False):
            data = json.dumps(value if value is not None else {'detail':'gateway unavailable'}).encode()
            self.send_response(503 if value is None else 200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            send(self.wfile,data,slow)
    class Agent(socketserver.StreamRequestHandler):
        def handle(self):
            payload = json.loads(self.rfile.readline())
            a = {'local_models':'inventory','audio_transcribe':'submit','transcription_task':'get'}[payload['name']]
            if a=='get':
                assert payload['arguments']=={'taskId':operation,'action':'get'}
            value = getdata(a)
            wire = dict(value=value, error='gateway unavailable' if value is None else None)
            send(self.wfile,(json.dumps(wire)+'\n').encode(),a=='get' and scenario=='trickle')
    class TCP(socketserver.ThreadingTCPServer):
        daemon_threads=True
    server = TCP(('127.0.0.1', 0),Agent) if live else ThreadingHTTPServer(('127.0.0.1',0), HTTP)
    port=server.server_address[1]
    thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.02},daemon=True)
    thread.start()
    env=dict(OPENDIRECTOR_AGENT_HOST='127.0.0.1' if live else '',OPENDIRECTOR_AGENT_PORT=str(port),OPENDIRECTOR_AGENT_SOCKET='',OPENDIRECTOR_SESSION='')
    args=['--url',f'http://127.0.0.1:{port}','--project',project,'model','verify','--deployment',deployment,'--asset-id',asset,'--operation-id',operation,'--timeout','1']
    try:
        stream = StringIO()
        with patch.dict(os.environ, env), patch.object(sys, 'argv', ['opendirector', *args]), redirect_stdout(stream):
            try:
                cli.main()
            except SystemExit as e:
                code=e.code
        elapsed=time.monotonic()-started[0] if started else 0
        try:
            output=json.loads(stream.getvalue())
        except json.JSONDecodeError:
            output={'status':'invalid JSON'}
    finally:
        stop.set()
        server.shutdown()
        server.server_close()
    wanted='running' if scenario=='sleep' else 'queued'
    good=actions==['inventory','submit','get']+([] if live else ['release']) and code==1
    if scenario in ('error','offline','cleanup'):
        good=good and elapsed<1 and output.get('status')=='queued' and output.get('taskId')==operation and output.get('pollError')=='unavailable' and 'gateway unavailable' not in stream.getvalue()
    else:
        good=good and .94<=elapsed<=1.35 and output.get('status')==wanted and output.get('taskId')==operation and not output.get('outputs') and 'pollError' not in output
    print('Agent TCP' if live else 'HTTP',scenario,'PASS' if good else 'FAIL', 'seconds_from_submit=%.3f'%elapsed, 'actions='+','.join(actions),'status='+str(output.get('status')), 'exit='+str(code),'pollError='+str(output.get('pollError')),flush=True)
    if not started:
        print('No submission')
    return good
if __name__=='__main__':
    cases=sys.argv[1:] or ['sleep','stall','trickle','error','offline','cleanup']
    results=[check(live,s) for s in cases for live in (False,True) if not (live and s in ('offline','cleanup'))]
    sys.exit(not all(results))
