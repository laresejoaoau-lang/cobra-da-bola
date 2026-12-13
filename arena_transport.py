"""Small read-only WebSocket transport. Mutations still use validated HTTP actions.
Fallback: /api/state polling. No browser-supplied game commands over this socket.
"""
import base64, hashlib, json, struct, socket, time, select, os
from urllib.parse import urlparse, parse_qs
GUID='258EAFA5-E914-47DA-95CA-C5AB0DC85B11'
def install(g):
 H=g['Handler'];old=H.do_GET
 def get(self):
  u=urlparse(self.path)
  if u.path!='/api/live':return old(self)
  if self.headers.get('Upgrade','').lower()!='websocket':return self.send_json({'error':'Use WebSocket.'},400)
  key=self.headers.get('Sec-WebSocket-Key','')
  try:
   if len(base64.b64decode(key,validate=True))!=16 or self.headers.get('Sec-WebSocket-Version')!='13':raise ValueError()
  except Exception:return self.send_json({'error':'Handshake inválido.'},400)
  origin=self.headers.get('Origin','');host=self.headers.get('Host','')
  if origin and urlparse(origin).netloc!=host:return self.send_json({'error':'Origem inválida.'},403)
  q=parse_qs(u.query);code=q.get('code',[''])[0];p=q.get('token',[''])[0]
  with g['LOCK']:
   r=g['ROOMS'].get(code)
   if not r or p not in r['players']:return self.send_json({'error':'Sessão inválida.'},404)
  self.send_response_only(101);self.send_header('Upgrade','websocket');self.send_header('Connection','Upgrade');self.send_header('Sec-WebSocket-Accept',base64.b64encode(hashlib.sha1((key+GUID).encode()).digest()).decode());self.end_headers();self.wfile.flush();self.close_connection=True
  sock=self.connection;sock.settimeout(3);last='';last_send=0
  def frame(payload,op=1):
   n=len(payload);head=bytes([0x80|op])+ (bytes([n]) if n<126 else b'\x7e'+struct.pack('!H',n) if n<65536 else b'\x7f'+struct.pack('!Q',n));sock.sendall(head+payload)
  def readn(n):
   out=b''
   while len(out)<n:
    b=sock.recv(n-len(out))
    if not b:raise EOFError()
    out+=b
   return out
  try:
   while True:
    if select.select([sock],[],[],.12)[0]:
     a,b=readn(2);op=a&15;n=b&127
     if n==126:n=struct.unpack('!H',readn(2))[0]
     elif n==127:n=struct.unpack('!Q',readn(8))[0]
     if not b&128 or n>1024:break
     mask=readn(4);raw=readn(n);data=bytes(v^mask[i%4] for i,v in enumerate(raw))
     if op==8:frame(data,8);break
     if op==9:frame(data,10)
     elif op not in (10,):break
    with g['LOCK']:
     r=g['ROOMS'].get(code)
     if not r or p not in r['players']:state=None
     else:
      r['players'][p]['last_seen']=g['now']();r['players'][p].pop('disconnect_at',None);state=g['output'](r,p)
    if state is None:frame(b'{"error":"Sala ou sessao nao encontrada."}');break
    compare=json.dumps({**state,'server_time':0},ensure_ascii=False,separators=(',',':'));t=time.monotonic()
    if compare!=last or t-last_send>1:
     frame(json.dumps(state,ensure_ascii=False,separators=(',',':')).encode());last=compare;last_send=t
  except (OSError,EOFError,ValueError):pass
 H.do_GET=get
