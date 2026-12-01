"""Fake Responses API: logs each request body, plays scripted tool calls. Step = number of tool outputs already in the input."""
import json,sys,threading,gzip
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
LOG,SCRIPT,PORT=sys.argv[1],json.load(open(sys.argv[2])),int(sys.argv[3])
lock=threading.Lock(); n=[0]
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        open(f'{LOG}/get.txt','a').write(self.path+'\n'); b=b'{"models":[],"data":[]}'
        self.send_response(200); self.send_header('content-type','application/json'); self.send_header('content-length',str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        b=self.rfile.read(int(self.headers.get('content-length',0)))
        if not self.path.rstrip('/').endswith('/responses'):
            open(f'{LOG}/get.txt','a').write('POST '+self.path+'\n'); self.send_response(404); self.end_headers(); return
        if self.headers.get('content-encoding')=='gzip': b=gzip.decompress(b)
        body=json.loads(b)
        with lock: n[0]+=1; k=n[0]; open(f'{LOG}/{k:03d}.json','w').write(json.dumps(body,ensure_ascii=False,indent=1))
        steps=sum(1 for i in body['input'] if i.get('type') in('function_call_output','custom_tool_call_output'))
        users=json.dumps([i for i in body['input'] if i.get('role')=='user' or i.get('type')=='agent_message']); prog=SCRIPT['main'] if 'MAINPROBE' in users else SCRIPT.get('sub',[]); o=prog[steps] if steps<len(prog) else None
        self.send_response(200); self.send_header('content-type','text/event-stream'); self.end_headers()
        def ev(t,d): self.wfile.write(f'event: {t}\ndata: {json.dumps(dict(type=t,**d))}\n\n'.encode())
        ev('response.created',{'response':{'id':f'r{k}'}})
        if o and 'freeform' in o: item={'type':'custom_tool_call','call_id':f'c{k}','name':o['tool'],'input':o['freeform']}
        elif o: item={'type':'function_call','call_id':f'c{k}','name':o['tool'],'arguments':json.dumps(o['input']),**({'namespace':o['namespace']} if 'namespace' in o else {})}
        else: item={'type':'message','role':'assistant','id':f'm{k}','content':[{'type':'output_text','text':'done'}]}
        ev('response.output_item.done',{'item':item})
        ev('response.completed',{'response':{'id':f'r{k}','usage':{'input_tokens':1,'input_tokens_details':None,'output_tokens':1,'output_tokens_details':None,'total_tokens':2}}})
ThreadingHTTPServer(('127.0.0.1',PORT),H).serve_forever()
