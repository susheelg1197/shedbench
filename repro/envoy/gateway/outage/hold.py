# Opens one HTTP connection, sends a request, then waits idle until the server closes it.
import socket,time,sys
s=socket.create_connection(('localhost',18080)); s.sendall(b'GET /fast HTTP/1.1\r\nHost: x\r\n\r\n'); time.sleep(1)
print('answer:',s.recv(65536)[:15].decode(),flush=True); open('/tmp/held','w').close(); t=time.time(); s.settimeout(100)
try: d=s.recv(100); print(f'connection closed after {time.time()-t:.0f} s ({len(d)} bytes)')
except TimeoutError: print('still open after 100 s')
