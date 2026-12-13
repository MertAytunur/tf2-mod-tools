"""Tiny MIPS32 (little-endian) disassembler - enough to read PSP game code."""
import struct
R = ['zero','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','fp','ra']
def s16(x): return x - 0x10000 if x & 0x8000 else x
def dis(w, pc):
    op = w >> 26; rs = w >> 21 & 31; rt = w >> 16 & 31; rd = w >> 11 & 31; sh = w >> 6 & 31; fn = w & 63; imm = w & 0xffff
    if w == 0: return 'nop'
    if op == 0:
        names = {0x21:'addu',0x23:'subu',0x24:'and',0x25:'or',0x26:'xor',0x27:'nor',0x2a:'slt',0x2b:'sltu',0x20:'add',0x22:'sub',0x0a:'movz',0x0b:'movn'}
        if fn in names:
            if fn == 0x25 and rt == 0: return f'move {R[rd]}, {R[rs]}'
            if fn == 0x21 and rt == 0: return f'move {R[rd]}, {R[rs]}'
            return f'{names[fn]} {R[rd]}, {R[rs]}, {R[rt]}'
        if fn in (0, 2, 3): return f'{ {0:"sll",2:"srl",3:"sra"}[fn]} {R[rd]}, {R[rt]}, {sh}'
        if fn in (4, 6, 7): return f'{ {4:"sllv",6:"srlv",7:"srav"}[fn]} {R[rd]}, {R[rt]}, {R[rs]}'
        if fn == 8: return f'jr {R[rs]}'
        if fn == 9: return f'jalr {R[rs]}'
        if fn in (0x18, 0x19, 0x1a, 0x1b): return f'{ {0x18:"mult",0x19:"multu",0x1a:"div",0x1b:"divu"}[fn]} {R[rs]}, {R[rt]}'
        if fn == 0x10: return f'mfhi {R[rd]}'
        if fn == 0x12: return f'mflo {R[rd]}'
        if fn == 0x2c: return f'max {R[rd]}, {R[rs]}, {R[rt]}'
        if fn == 0x2d: return f'min {R[rd]}, {R[rs]}, {R[rt]}'
        return f'special fn={fn:#x} rs={R[rs]} rt={R[rt]} rd={R[rd]}'
    if op == 1:
        n = {0:'bltz',1:'bgez',2:'bltzl',3:'bgezl',0x11:'bgezal'}.get(rt, f'regimm{rt}')
        return f'{n} {R[rs]}, {pc + 4 + s16(imm) * 4:#x}'
    if op in (2, 3): return f'{"j" if op == 2 else "jal"} {((pc & 0xf0000000) | (w & 0x3ffffff) << 2):#x}'
    if op in (4, 5, 0x14, 0x15): return f'{ {4:"beq",5:"bne",0x14:"beql",0x15:"bnel"}[op]} {R[rs]}, {R[rt]}, {pc + 4 + s16(imm) * 4:#x}'
    if op in (6, 7, 0x16, 0x17): return f'{ {6:"blez",7:"bgtz",0x16:"blezl",0x17:"bgtzl"}[op]} {R[rs]}, {pc + 4 + s16(imm) * 4:#x}'
    if op in (8, 9): return f'li {R[rt]}, {s16(imm)}' if rs == 0 else f'addiu {R[rt]}, {R[rs]}, {s16(imm)}'
    if op in (0xa, 0xb): return f'{"slti" if op == 0xa else "sltiu"} {R[rt]}, {R[rs]}, {s16(imm)}'
    if op in (0xc, 0xd, 0xe): return f'{ {0xc:"andi",0xd:"ori",0xe:"xori"}[op]} {R[rt]}, {R[rs]}, {imm:#x}'
    if op == 0xf: return f'lui {R[rt]}, {imm:#x}'
    mem = {0x20:'lb',0x21:'lh',0x23:'lw',0x24:'lbu',0x25:'lhu',0x28:'sb',0x29:'sh',0x2b:'sw',0x22:'lwl',0x26:'lwr',0x2a:'swl',0x2e:'swr',0x31:'lwc1',0x39:'swc1'}
    if op in mem: return f'{mem[op]} {R[rt]}, {s16(imm)}({R[rs]})'
    if op == 0x1f:
        if fn == 0x20: return f'{ {0x10:"seb",0x18:"seh"}.get(sh, "bshfl")} {R[rd]}, {R[rt]}'
        if fn == 0: return f'ext {R[rt]}, {R[rs]}, {sh}, {rd + 1}'
        if fn == 4: return f'ins {R[rt]}, {R[rs]}, {sh}, {rd - sh + 1}'
    return f'.word {w:#010x} (op {op:#x})'
def func_bounds(b, off, base=0x54):
    """crude: scan back to previous 'jr ra' + delay slot, forward to next 'jr ra' + delay."""
    s = off & ~3
    while s > base and struct.unpack_from('<I', b, s - 8)[0] != 0x03e00008: s -= 4
    e = off & ~3
    while struct.unpack_from('<I', b, e)[0] != 0x03e00008: e += 4
    return s, e + 8
def listing(b, s, e, base=0x54):
    out = []
    for o in range(s, e, 4):
        w = struct.unpack_from('<I', b, o)[0]; out.append(f'{o - base:06x}: {dis(w, o - base)}')
    return '\n'.join(out)
