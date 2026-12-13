"""Extract files from the ISO whose path contains any of the given substrings.
usage: isoextract.py <iso> <filelist.txt> <outdir> <substr> [substr...]"""
import sys, os
iso, flist, out = sys.argv[1:4]
subs = sys.argv[4:]
n = 0
with open(iso, 'rb') as f:
    for line in open(flist, encoding='utf-8'):
        parts = line.split(None, 2)
        if len(parts) != 3 or not parts[0].isdigit(): continue
        lba, sz, p = int(parts[0]), int(parts[1]), parts[2].strip()
        if not any(s in p for s in subs): continue
        dst = os.path.join(out, p.lstrip('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        f.seek(lba * 2048)
        with open(dst, 'wb') as o: o.write(f.read(sz))
        n += 1
print('extracted', n)
