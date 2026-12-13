"""Minimal client for PPSSPP's remote debugger (Settings > Tools > Developer tools > Allow remote debugger).
The debugger is a websocket at ws://127.0.0.1:<port>/debugger; the port is found from PPSSPP's listening sockets.
Only talks to localhost. Used to find duel-state flags at run time (binary notes).
  python ppdbg.py status                     game id and whether the CPU is running
  python ppdbg.py read <addr hex> <size>     hex dump
  python ppdbg.py dump <addr hex> <size> <file>   save memory to a file
  python ppdbg.py modules                    loaded modules with their base addresses"""
import sys, os, socket, base64, json, struct, subprocess, re

def find_port():
    out = subprocess.run(['netstat', '-ano', '-p', 'TCP'], capture_output=True, text=True).stdout
    pids = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq PPSSPPWindows64.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout
    pid = {l.split('","')[1] for l in pids.splitlines() if '","' in l}
    ports = []
    for l in out.splitlines():
        p = l.split()
        if len(p) == 5 and p[3] == 'LISTENING' and p[4] in pid and p[1].startswith(('127.0.0.1:', '0.0.0.0:')):
            ports.append(int(p[1].rsplit(':', 1)[1]))
    return ports

class Dbg:
    def __init__(self, port=None):
        ports = [port] if port else find_port()
        last = None
        for p in ports:
            try:
                self.s = socket.create_connection(('127.0.0.1', p), timeout=10)
                key = base64.b64encode(os.urandom(16)).decode()
                self.s.sendall((f'GET /debugger HTTP/1.1\r\nHost: 127.0.0.1:{p}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                                f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
                resp = b''
                while b'\r\n\r\n' not in resp: resp += self.s.recv(4096)
                if b' 101 ' in resp.split(b'\r\n')[0]: self.port = p; return
                last = resp[:80]
            except OSError as e:
                last = e
        raise SystemExit(f'no PPSSPP debugger found (ports {ports}): {last}. Is "Allow remote debugger" on and the game running?')

    def _send(self, obj):
        data = json.dumps(obj).encode(); mask = os.urandom(4)
        hdr = bytearray([0x81])
        n = len(data)
        if n < 126: hdr.append(0x80 | n)
        elif n < 65536: hdr += bytes([0x80 | 126]) + struct.pack('>H', n)
        else: hdr += bytes([0x80 | 127]) + struct.pack('>Q', n)
        self.s.sendall(bytes(hdr) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _recv_exact(self, n):
        b = b''
        while len(b) < n:
            c = self.s.recv(n - len(b))
            if not c: raise EOFError
            b += c
        return b

    def _recv(self):
        msg = b''
        while True:
            h = self._recv_exact(2); fin = h[0] & 0x80; op = h[0] & 0x0F; n = h[1] & 0x7F
            if n == 126: n = struct.unpack('>H', self._recv_exact(2))[0]
            elif n == 127: n = struct.unpack('>Q', self._recv_exact(8))[0]
            payload = self._recv_exact(n)
            if op == 9: continue                       # ping (unanswered is fine for short sessions)
            msg += payload
            if fin: return json.loads(msg.decode())

    def call(self, event, **kw):
        tic = os.urandom(4).hex()
        self._send(dict(event=event, ticket=tic, **kw))
        while True:
            r = self._recv()
            if r.get('ticket') == tic or (r.get('event') == 'error' and r.get('ticket') == tic): return r
            if r.get('event') == 'error': raise RuntimeError(r)

    def read(self, addr, size):
        out = b''
        for o in range(0, size, 0x100000):
            n = min(0x100000, size - o)
            r = self.call('memory.read', address=addr + o, size=n)
            if 'base64' not in r: raise RuntimeError(r)
            out += base64.b64decode(r['base64'])
        return out

    def write(self, addr, data):
        return self.call('memory.write', address=addr, base64=base64.b64encode(data).decode())

if __name__ == '__main__':
    a = sys.argv[1:]
    d = Dbg()
    if a[0] == 'status':
        print('port', d.port, d.call('game.status'), d.call('cpu.status'))
    elif a[0] == 'read':
        b = d.read(int(a[1], 16), int(a[2], 0))
        for i in range(0, len(b), 16): print(f'{int(a[1],16)+i:08X}: ' + b[i:i+16].hex(' '))
    elif a[0] == 'dump':
        open(a[3], 'wb').write(d.read(int(a[1], 16), int(a[2], 0))); print('saved', a[3])
    elif a[0] == 'modules':
        r = d.call('hle.module.list')
        for m in r.get('modules', []): print(f"{m.get('address', 0):08X} {m.get('size', 0):8X} {m.get('name')}")
