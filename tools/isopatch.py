"""Replace a file inside an ISO9660 image with a bigger version: the new data is written at a fixed spot just past the
original image and the file's directory record (extent + size) and the volume size are updated."""
import struct
SECT = 2048
def find_record(f, path):
    """-> absolute byte offset of the directory record for /A/B/file"""
    f.seek(16 * SECT); pvd = f.read(SECT)
    lba, size = struct.unpack_from('<I', pvd, 156 + 2)[0], struct.unpack_from('<I', pvd, 156 + 10)[0]
    parts = [p for p in path.split('/') if p]
    for depth, part in enumerate(parts):
        f.seek(lba * SECT); data = f.read(size); i = 0; found = None
        while i < len(data):
            n = data[i]
            if n == 0: i = (i // SECT + 1) * SECT; continue
            nl = data[i + 32]; name = data[i + 33:i + 33 + nl].decode('ascii', 'replace').split(';')[0]
            if name.upper() == part.upper():
                found = (lba * SECT + i, struct.unpack_from('<I', data, i + 2)[0], struct.unpack_from('<I', data, i + 10)[0]); break
            i += n
        if not found: raise SystemExit(f'ISO: {part} not found in {path}')
        if depth == len(parts) - 1: return found
        _, lba, size = found
def relocate(f, path, data, at_lba):
    rec, old_lba, old_size = find_record(f, path)
    f.seek(at_lba * SECT); f.write(data + bytes(-len(data) % SECT))
    end = at_lba + (len(data) + SECT - 1) // SECT
    f.truncate(end * SECT)
    f.seek(rec + 2); f.write(struct.pack('<I', at_lba) + struct.pack('>I', at_lba) + struct.pack('<I', len(data)) + struct.pack('>I', len(data)))
    f.seek(16 * SECT + 80); f.write(struct.pack('<I', end) + struct.pack('>I', end))
    return old_lba, old_size, end

def restore(f, orig, path, orig_sectors):
    """Undo relocate(): copy the file's original directory record and volume size back from the untouched ISO and cut
    the image back to its original length. The original file data was never overwritten."""
    rec, lba, size = find_record(orig, path)
    orig.seek(rec + 2); f.seek(rec + 2); f.write(orig.read(16))
    orig.seek(16 * SECT + 80); f.seek(16 * SECT + 80); f.write(orig.read(8))
    f.truncate(orig_sectors * SECT)

def replace_in_place(f, path, data):
    """Overwrite a file with data that fits in the sectors it already occupies; updates the size in its directory record."""
    rec, lba, size = find_record(f, path)
    room = (size + SECT - 1) // SECT * SECT
    if len(data) > room: raise SystemExit(f'ISO: new {path} ({len(data)} bytes) does not fit in {room} bytes')
    f.seek(lba * SECT); f.write(data + bytes(room - len(data)))
    f.seek(rec + 10); f.write(struct.pack('<I', len(data)) + struct.pack('>I', len(data)))
