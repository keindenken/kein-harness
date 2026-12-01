"""Fake Messages API: logs each request, plays scripted tool calls. Stateless: step = assistant tool_use count."""
import json,sys,os,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
LOG,SCRIPT,PORT=sys.argv[1],json.load(open(sys.argv[2])),int(sys.argv[3])
lock=threading.Lock(); n=[0]
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self): self.send_response(404); self.end_headers()
    do_HEAD=do_GET
    def do_POST(self):
        b=self.rfile.read(int(self.headers.get('content-length',0)))
        if 'count_tokens' in self.path:
            o=b'{"input_tokens":10}'; self.send_response(200); self.send_header('content-type','application/json'); self.send_header('content-length',str(len(o))); self.end_headers(); self.wfile.write(o); return
        if '/v1/messages' not in self.path: self.send_response(404); self.end_headers(); return
        body=json.loads(b)
        with lock:
            n[0]+=1; open(f'{LOG}/{n[0]:03d}.json','w').write(json.dumps(body,ensure_ascii=False,indent=1))
        ms=body['messages']; first=json.dumps(ms[:2]); steps=sum(1 for m in ms if m['role']=='assistant' and isinstance(m['content'],list) for c in m['content'] if c.get('type')=='tool_use')
        prog=[]
        if body.get('tools') and len(body['tools'])>1:
            prog=SCRIPT['sub'] if 'SUBPROBE' in first and 'MAINPROBE' not in first else SCRIPT['main']
        out=prog[steps] if steps<len(prog) else None
        self.send_response(200); self.send_header('content-type','text/event-stream'); self.end_headers()
        def ev(t,d): self.wfile.write(f'event: {t}\ndata: {json.dumps(dict(type=t,**d))}\n\n'.encode())
        ev('message_start',{'message':{'id':f'msg_{n[0]}','type':'message','role':'assistant','model':body['model'],'content':[],'stop_reason':None,'stop_sequence':None,'usage':{'input_tokens':1,'output_tokens':1}}})
        if out:
            ev('content_block_start',{'index':0,'content_block':{'type':'tool_use','id':f'toolu_{n[0]:04d}','name':out['tool'],'input':{}}})
            ev('content_block_delta',{'index':0,'delta':{'type':'input_json_delta','partial_json':json.dumps(out['input'])}})
        else:
            ev('content_block_start',{'index':0,'content_block':{'type':'text','text':''}}); ev('content_block_delta',{'index':0,'delta':{'type':'text_delta','text':'done'}})
        ev('content_block_stop',{'index':0}); ev('message_delta',{'delta':{'stop_reason':'tool_use' if out else 'end_turn','stop_sequence':None},'usage':{'output_tokens':1}}); ev('message_stop',{})
ThreadingHTTPServer(('127.0.0.1',PORT),H).serve_forever()
