"""English text paths for the hash-checked KanoYan ELF. Addresses are module-relative."""
import struct


def english(elf):
    out = bytearray(elf)

    def patch(pc, *words):
        struct.pack_into(f"<{len(words)}I", out, pc + 0xc0, *words)

    def branch(pc, target):
        return ((target - pc - 4) // 4) & 0xffff

    # MojiFont: use half the active font size for ASCII in both draw and
    # measurement mode. Keep the original full-size fallback for Japanese.
    # 4d80..84 loads the active size from the font manager (relocated),
    # including <fs> changes. The object's +0x12 stays at the default 16.
    patch(0x4d20, 0x10000000 | branch(0x4d20, 0x4d80),
          0x2e260080,  # sltiu a2,s1,128
          0x00e6280b,  # movn a1,a3,a2
          0x00852021,  # addu a0,a0,a1
          0x10000000 | branch(0x4d30, 0x4d90),
          0xa6040008)  # sh a0,8(s0)
    patch(0x4d88, 0x10000000 | branch(0x4d88, 0x4d28),
          0x00053842)  # srl a3,a1,1

    # FONT16 has yen at ASCII 5c. Draw slash (index 15) with the sprite
    # renderer's vertical flip flag instead. Reuse the now dead VWF math.
    patch(0x4b18, 0xafa00028, 0x10000000 | branch(0x4b1c, 0x4d40))
    patch(0x4d40,
          0x3a89003c,  # xori t1,s4,60
          0x15200000 | branch(0x4d44, 0x4b24),
          0x02802021,  # move a0,s4
          0x3404000f,  # ori a0,zero,15
          0x34090002,  # ori t1,zero,2
          0x10000000 | branch(0x4d54, 0x4b24),
          0xafa90028)  # sw t1,40(sp)
    for pc in (0x4be4, 0x4c0c, 0x4c34):
        patch(pc, 0x8fa90028)  # lw t1,40(sp), including both shadow passes

    # The scenario parser normalizes all glyphs into 2-byte Japanese before
    # building runs. English uses one byte throughout, including typewriter
    # lengths. Keep '<' for markup and reserve 1c for a literal less-than.
    patch(0x64368,
          0x3885001c,  # xori a1,a0,28
          0x14a00002,  # bnez a1,64378
          0x26310001,  # addiu s1,s1,1
          0x3404003c,  # ori a0,zero,60
          0x00802821,  # move a1,a0
          0x8ec40000,  # lw a0,0(s6)
          0x10000018,  # b 643e4
          0)
    patch(0x64484, 0x00802821)  # a1 = a0
    patch(0x65528, 0x00802821)
    patch(0x65638, 0x00a03021)  # a2 = a1
    patch(0x6564c, 0x00803021)  # a2 = a0
    for pc in (0x64494, 0x65538, 0x68124):
        patch(pc, 0)  # copy in bytes

    # Draw literal strings, including '%' during gradual reveal. Keep each
    # original jal relocation, targeting the non-formatting overload.
    patch(0x64f4c, 0x0c000000 | (0x3cc8 >> 2))
    for pc in (0x5d3dc, 0x5d49c, 0x6790c, 0x6825c, 0x6842c, 0x6a7a4):
        patch(pc, 0x0c000000 | (0x3dd8 >> 2))
    return bytes(out)
